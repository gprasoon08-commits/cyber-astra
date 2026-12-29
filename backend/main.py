import re
import time
from io import BytesIO
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from google.genai import types
from PIL import Image
from .threat_intel.schemas import Lookup, Status as ReputationStatus
from .threat_intel.service import service

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import agent, gemini_client
from .session_manager import COOKIE, browser_case, lifespan, sessions
from .config import load_settings
from .community import router as community_router
from .live import voice
from .risk_engine import assess
from .incident_response import Dashboard, dashboard
from .risk_schema import Confirmation
from .schemas import ChatRequest, ChatResponse, Language, Status

app = FastAPI(
    lifespan=lifespan,
    title="Cyber Astra API",
    description="Backend foundation for multilingual cyber fraud prevention and intelligent incident response.",
)
settings = load_settings()
app.state.community_db = settings.database_path
app.include_router(community_router)
MAX_BODY = 32 * 1024


class BodyLimit:
    """Count incoming bytes before FastAPI parses JSON, including chunked uploads."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        size = 0
        limit = 3 * 1024**2 if scope.get("path") == "/api/screenshot" else MAX_BODY

        async def limited_receive():
            nonlocal size
            event = await receive()
            size += len(event.get("body", b""))
            if size > limit:
                raise HTTPException(413, "Request exceeds size limit.")
            return event

        async def private_send(event):
            if event["type"] == "http.response.start" and scope["path"].startswith("/api/"):
                headers = event.setdefault("headers", [])
                if (b"cache-control", b"no-store") not in headers:
                    headers.append((b"cache-control", b"no-store"))
            await send(event)

        await self.app(scope, limited_receive, private_send)


app.add_middleware(BodyLimit)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # Default validation details may echo private input.
    if request.url.path.startswith("/api/community/"):
        return JSONResponse({"detail": "Use a public domain only, without private details or paths."}, status_code=422)
    if request.url.path == "/api/risk":
        return JSONResponse({"detail": "Use yes or no answers and a supported language."}, status_code=422)
    if request.url.path == "/api/link":
        return JSONResponse({"detail": "Check the HTTP(S) link and language."}, status_code=422)
    return JSONResponse(
        {"detail": "Provide a message (1–2000 characters) and language (english, telugu or tenglish)."},
        status_code=422,
    )


@app.get("/")
def root() -> dict[str, str]:
    return {"name": app.title, "description": app.description}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/status")
def status() -> Status:
    return Status(credentials_configured="GEMINI_API_KEY" not in settings.missing,
                  model_configured="GEMINI_MODEL" not in settings.missing)


@app.post("/api/session")
async def start_session(case=Depends(browser_case)):
    missing = [name for name, value in (
        ("GEMINI_API_KEY", settings.api_key.get_secret_value()),
        ("GEMINI_LIVE_MODEL", settings.live_model),
    ) if not value]
    return {"ready": True, "voice_missing": missing, "busy": case.busy}


@app.delete("/api/session")
async def clear_session(request: Request, response: Response):
    sessions.items.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE)
    return {"cleared": True}


@app.get("/api/emergency")
async def emergency(language: Language = "english"):
    return {"response": agent.EMERGENCY[language]}


@app.get("/api/risk")
async def current_risk(language: Language | None = None, case=Depends(browser_case)) -> Dashboard:
    return dashboard(case, language)


@app.post("/api/risk")
async def confirm_risk(data: Confirmation, case=Depends(browser_case)) -> Dashboard:
    if case.busy:
        raise HTTPException(409, "Finish this turn before confirming.")
    case.language = data.language
    case.confirm(**data.facts.model_dump(exclude_none=True))
    return dashboard(case)


@app.post("/api/chat")
async def chat(data: ChatRequest, case=Depends(browser_case)) -> ChatResponse:
    if re.search(r"(?i)https?:|www\.|\b[a-z0-9-]+\.[a-z]{2,}(?:/|\b)", data.message) and not (agent.reports_loss(data.message) or agent.reports_takeover(data.message)):
        raise HTTPException(422, "Use URL mode to review a public link and approve sharing.")
    return await respond(data, case)


async def respond(data, case, image=None, source="chat"):
    if case.busy:
        raise HTTPException(409, "Finish the current session turn first.")
    case.busy = True
    try:
        case.language = data.language
        agent.observe(case, data.message, source)
        reply = agent.priority(case) or await ask(data, case, image)
        return ChatResponse(response=reply, language=data.language)
    finally:
        case.busy = False


async def ask(data, case, image):
    if settings.missing:
        raise HTTPException(503, "Configure " + ", ".join(settings.missing) + " and restart.")
    try:
        reply = await gemini_client.generate(data, settings, case, image)
    except gemini_client.GeminiError as error:
        if fallback := agent.priority(case):
            return fallback
        raise HTTPException(error.status, str(error)) from None
    return agent.finish(case, reply)


@app.get("/api/reputation/providers")
async def providers():
    return {"virustotal": bool(settings.vt_key.get_secret_value()),
            "google": bool(settings.browsing_key.get_secret_value())}


@app.post("/api/link")
async def link(data: Lookup, case=Depends(browser_case)):
    if case.busy:
        raise HTTPException(409, "Finish the current turn first.")
    if case.reported.lost_money or case.reported.takeover:
        return ChatResponse(language=data.language, response=" ".join(assess(case, data.language).actions))
    case.busy = True
    case.evidence = None
    try:
        try:
            masked, evidence = await service.lookup(data, settings)
        except TimeoutError:
            raise HTTPException(503, "Reputation service busy. Try again later.") from None
        except PermissionError:
            raise HTTPException(403, "Consent is required for this lookup.") from None
        except ValueError:
            raise HTTPException(422, "Use a public HTTP(S) domain without private details, ports, query or fragment.") from None

        case.language = data.language
        agent.observe(case, "", "link")
        case.evidence = evidence.model_dump(mode="json")
        case.evidence_until = time.monotonic() + evidence.valid_for
        urgent = agent.priority(case)
        explanation = None
        if not urgent and not settings.missing and evidence.status != ReputationStatus.DOWN:
            prompt = ChatRequest(language=data.language, message=(
                "Call check_url_reputation. Give one short preventive explanation based only on "
                "these normalized facts. No counts, provider names, URLs or verdicts. "
                + evidence.model_dump_json()))
            try:
                answer = await gemini_client.generate(prompt, settings, case)
                if not agent.UNSAFE.search(answer) and not re.search(
                    r"(?i)https?:|virustotal|google|\d|\bsafe\b|malicious|confirmed|verified|harmless|detected", answer
                ):
                    explanation = answer
            except gemini_client.GeminiError:
                pass  # Provider evidence survives a model outage.
        actions = {
            "english": "Do not open the link. Verify through the official app. No result proves safety.",
            "telugu": "లింక్ తెరవవద్దు. అధికారిక యాప్ ద్వారా తనిఖీ చేయండి. ఏ ఫలితమూ భద్రతకు హామీ కాదు.",
            "tenglish": "Link open cheyakandi. Official app lo verify cheyandi. Safety guarantee ledu.",
        }
        advice = urgent or agent.finish(case, actions[data.language])
        return {"success": True, "language": data.language, "response": advice,
                "masked_url": masked, "evidence": evidence, "explanation": explanation}
    finally:
        case.busy = False


def check_image(raw, mime):
    try:
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG"]) as image:
            if (Image.MIME[image.format] != mime or image.width * image.height > 8000000
                    or getattr(image, "is_animated", False)):
                raise ValueError()
            image.load()
            # Re-encode pixels to remove metadata and trailing data.
            clean = BytesIO()
            image.convert("RGB").save(clean, format="JPEG", quality=90)
            return types.Part.from_bytes(data=clean.getvalue(), mime_type="image/jpeg")
    except Exception:
        raise HTTPException(422, "Use a valid PNG or JPEG up to 8 megapixels.") from None


@app.post("/api/screenshot")
async def screenshot(request: Request, language: Language, case=Depends(browser_case)) -> ChatResponse:
    mime = request.headers.get("content-type")
    if mime not in {"image/png", "image/jpeg"}:
        raise HTTPException(415, "Use PNG or JPEG.")
    image = await run_in_threadpool(check_image, await request.body(), mime)
    return await respond(ChatRequest(language=language,
        message="Explain signs of fraud in this screenshot and suggest safe next steps."), case, image, "screenshot")


@app.websocket("/api/voice")
async def live_audio(ws: WebSocket, language: str):
    await voice(ws, language, settings)


app.mount("/app", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend",
                             html=True), name="app")
