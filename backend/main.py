from io import BytesIO
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from google.genai import types
from PIL import Image
from pydantic import HttpUrl, field_validator

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import agent, gemini_client
from .session_manager import COOKIE, browser_case, lifespan, sessions
from .config import load_settings
from .live import voice
from .schemas import ChatRequest, ChatResponse, Language, Status

app = FastAPI(
    lifespan=lifespan,
    title="Cyber Astra API",
    description="Backend foundation for multilingual cyber fraud prevention and intelligent incident response.",
)
settings = load_settings()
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

        await self.app(scope, limited_receive, send)


app.add_middleware(BodyLimit)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # Default validation details may echo private input.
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
    return {"ready": True}


@app.delete("/api/session")
async def clear_session(request: Request, response: Response):
    sessions.items.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE)
    return {"cleared": True}


@app.get("/api/emergency")
async def emergency(language: Language = "english"):
    return {"response": agent.EMERGENCY[language]}


@app.post("/api/chat")
async def chat(data: ChatRequest, case=Depends(browser_case)) -> ChatResponse:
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


class LinkRequest(ChatRequest):
    message: HttpUrl

    @field_validator("message", mode="before")
    @classmethod
    def check_link(cls, value):
        if (not isinstance(value, str) or len(value) > 1800
                or not value.lower().startswith(("http://", "https://"))
                or any(c.isspace() for c in value)):
            raise ValueError("Invalid URL")
        return value


@app.post("/api/link")
async def link(data: LinkRequest, case=Depends(browser_case)) -> ChatResponse:
    url = data.message
    if url.username or url.password or len(str(url)) > 1800:
        raise HTTPException(422, "Use a shorter HTTP(S) link without credentials.")
    return await respond(ChatRequest(language=data.language,
        message=f"Explain warning signs in this URL string without opening it: {url}"), case, source="link")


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
