"""Bridge bounded binary audio frames and transcript events for one browser."""
import asyncio
import time
import logging
import ssl
import socket
from contextlib import asynccontextmanager, AsyncExitStack

from fastapi import WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types
from websockets.exceptions import ConnectionClosed

from .agent import instructions, observe, reports_loss, reports_takeover, priority
from .agent_tools import TOOLS, ToolBudget
from .prompts import LANGUAGES, SYSTEM
from .session_manager import COOKIE, sessions


async def upstream(ws, session):
    start = time.monotonic()
    total = 0
    while True:
        event = await ws.receive()
        if event["type"] == "websocket.disconnect":
            return
        audio = event.get("bytes")
        if not audio or len(audio) > 8192 or len(audio) % 2:
            raise ValueError("Invalid audio frame")
        total += len(audio)
        if total > (time.monotonic() - start + 2) * 36000:
            raise ValueError("Audio exceeds real time")
        await session.send_realtime_input(
            audio=types.Blob(data=audio, mime_type="audio/pcm;rate=16000")
        )


logger = logging.getLogger("uvicorn.error")


def diagnose(error):
    """Return a fixed code and message only. Never log provider exception text."""
    code = getattr(error, "code", None) or getattr(getattr(error, "response", None), "status_code", None)
    if isinstance(error, ConnectionClosed):
        code = error.rcvd.code if error.rcvd else 1006
    detail = str(error).lower()
    if code == 429 or any(x in detail for x in ("quota", "resource_exhausted", "rate limit")):
        return "QUOTA", "Voice quota reached. Check Gemini Live quota or try later."
    if code == 401 or any(x in detail for x in ("api key", "api_key_invalid", "unauthenticated")):
        return "AUTH", "Authentication failed. Check GEMINI_API_KEY on the server."
    if code == 403 or "permission_denied" in detail or "permission denied" in detail:
        return "PERMISSION", "Gemini Live access denied. Check project permissions and key restrictions."
    if code == 404 or "not found" in detail or "model is not supported" in detail:
        return "MODEL", "Live model unavailable. Check GEMINI_LIVE_MODEL and model access."
    if "unsupported" in detail and ("tool" in detail or "function" in detail):
        return "CONFIG", "Live tools rejected. Check the selected model and SDK."
    if code in (400, 1007) or "invalid argument" in detail or "function declaration" in detail:
        return "CONFIG", "Gemini rejected the session configuration. Check Live model and tools."
    if code == 1008:
        return "POLICY", "Live session rejected. Check GEMINI_LIVE_MODEL and project permissions."
    if isinstance(error, ssl.SSLError):
        return "TLS", "Secure connection failed. Check certificates and the system clock."
    if isinstance(error, socket.gaierror):
        return "DNS", "DNS lookup failed for the Gemini service."
    if isinstance(error, TimeoutError):
        return "TIMEOUT", "Gemini Live handshake timed out."
    if isinstance(error, (ConnectionError, OSError)) or code in (1006, 1011, 1012, 1013, 500, 502, 503, 504):
        return "TRANSPORT", "Gemini Live disconnected. Check network or service availability."
    if isinstance(error, (TypeError, ImportError, AttributeError)):
        return "SDK", "Live SDK compatibility error. Install requirements.txt and run the diagnostic."
    if isinstance(error, ValueError):
        return "DATA", "Invalid Live data or tool request. Run the voice diagnostic."
    return "UNKNOWN", "Unexpected Live error. Run python -m backend.live_check for the failure stage."


def live_config(case, model=""):
    language = LANGUAGES[case.language] if case.language != "tenglish" else "natural spoken Telugu mixed with English"
    tools = TOOLS
    speech = None
    if model.removeprefix("models/") in {"gemini-live-1", "gemini-4-live"}:
        # Wait for validated results before speaking. Leave text and legacy schemas unchanged.
        tools = [tool.model_copy(deep=True) for tool in TOOLS]
        for declaration in tools[0].function_declarations:
            declaration.behavior = types.Behavior.BLOCKING
        speech = types.SpeechConfig(language_code="en-IN" if case.language == "english" else "te-IN")
    return types.LiveConnectConfig(
        speech_config=speech,
        response_modalities=["AUDIO"], input_audio_transcription={},
        output_audio_transcription={}, tools=tools,
        system_instruction=instructions(case, language, live=True),
    )


@asynccontextmanager
async def connect_live(client, model, config, recover=True, language="english"):
    """Bound setup separately from the conversation. Never replay citizen audio."""
    async with AsyncExitStack() as stack:
        for attempt in range(2):
            try:
                async with asyncio.timeout(7):
                    session = await stack.enter_async_context(client.live.connect(model=model, config=config))
                if hasattr(session, "setup_complete") and session.setup_complete is None:
                    raise ConnectionError("Missing setup acknowledgement")
                break
            except Exception as error:
                kind, _ = diagnose(error)
                logger.warning("Live stage=handshake result=%s attempt=%d", kind, attempt + 1)
                if not recover or attempt:
                    raise
                if kind == "CONFIG" and config.tools:
                    config = config.model_copy(update={
                        "tools": None, "speech_config": None,
                        "system_instruction": SYSTEM + " Reply in " + LANGUAGES[language] +
                            ". No tools are available. Ask for clarification if needed."
                    })
                elif kind in {"TIMEOUT", "TRANSPORT", "DNS"}:
                    await asyncio.sleep(0.35)
                else:
                    raise
        yield session, bool(config.tools)


class SpokenTurn:
    """Hold only the current transcription. Commit short answers even on early stop."""
    def __init__(self, case):
        self.case = case
        self.text = ""

    def append(self, chunk):
        self.text = (self.text + chunk)[-2000:]
        # Detect urgent reports immediately without treating a partial 'yes' as final.
        if reports_loss(self.text) or reports_takeover(self.text):
            observe(self.case, self.text)

    def flush(self):
        if self.text:
            observe(self.case, self.text)
            self.text = ""


async def downstream(ws, session, case, turn):
    budget = ToolBudget()
    warned = False
    while True:
        received = False
        async for event in session.receive():
            received = True
            content = event.server_content
            if content and content.input_transcription and content.input_transcription.text:
                turn.append(content.input_transcription.text)
            if event.tool_call:
                # A model may request the assessment before the final turn marker.
                # Apply only the citizen transcript, never tool-supplied score inputs.
                if turn.text:
                    observe(case, turn.text)
                calls = event.tool_call.function_calls or []
                if not calls or len(calls) > budget.remaining:
                    raise ValueError("Tool limit")
                try:
                    responses = budget.run(case, calls)
                except ValueError:
                    # Return a refusal for invalid arguments without dropping audio.
                    responses = [types.FunctionResponse(
                        id=call.id, name=call.name or "unknown",
                        response={"error": "Invalid tool or arguments. Use only declared fields."}
                    ) for call in calls]
                await session.send_tool_response(function_responses=responses)
            if content and content.turn_complete:
                turn.flush()
            if (case.incident.lost_money or case.reported.takeover) and not warned:
                await ws.send_json({"type": "assistant", "text": priority(case)})
                warned = True
            if not content:
                continue
            if content.interrupted:
                await ws.send_json({"type": "interrupt"})
            for name, part in (("user", content.input_transcription),
                               ("assistant", content.output_transcription)):
                if part and part.text:
                    await ws.send_json({"type": name, "text": part.text})
            if content.model_turn:
                for part in content.model_turn.parts or []:
                    blob = part.inline_data
                    if blob and (blob.mime_type or "").startswith("audio/pcm") and blob.data:
                        await ws.send_bytes(blob.data)
            if content.turn_complete:
                budget = ToolBudget()
                missing = case.incident.missing()
                case.pending = missing[0] if missing and case.history else None
                await ws.send_json({"type": "turn"})
        if not received:
            raise ConnectionError()


async def bridge(ws, session, case):
    turn = SpokenTurn(case)
    tasks = [asyncio.create_task(upstream(ws, session)),
             asyncio.create_task(downstream(ws, session, case, turn))]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            turn.flush()


async def voice(ws: WebSocket, language, settings):
    host = ws.headers.get("host")
    scheme = "https" if ws.url.scheme == "wss" else "http"
    if (ws.headers.get("origin") != f"{scheme}://{host}" or
            (scheme == "http" and ws.url.hostname not in {"localhost", "127.0.0.1", "::1"})
            or language not in LANGUAGES):
        await ws.close(code=1008)
        return
    await ws.accept()
    key = settings.api_key.get_secret_value()
    if not key or not settings.live_model:
        missing = "GEMINI_API_KEY" if not key else "GEMINI_LIVE_MODEL"
        await ws.close(1008, f"setup/CONFIG: Set {missing} in the server .env and restart.")
        return
    _, case = sessions.get(ws.cookies.get(COOKIE))
    if case.busy:
        await ws.close(1008, "Finish the current turn first.")
        return
    case.language = language
    case.busy = True
    stage = "client"
    try:
        config = live_config(case, settings.live_model)
        async with genai.Client(api_key=key, vertexai=False, http_options={"api_version": "v1beta"}).aio as client:
            stage = "handshake"
            async with connect_live(client, settings.live_model, config, language=language) as (session, tools):
                stage = "stream"
                logger.info("Live stage=ready tools=%s", tools)
                await ws.send_json({"type": "ready", "tools": tools})
                async with asyncio.timeout(300):
                    await bridge(ws, session, case)
    except WebSocketDisconnect:
        return
    except asyncio.CancelledError:
        # Starlette can cancel the endpoint while the browser disconnects.
        if ws.client_state.name == "CONNECTED":
            raise
    except Exception as error:
        kind, reason = diagnose(error)
        if stage == "stream" and kind == "TIMEOUT":
            reason = "Voice session timed out. Start again."
        logger.warning("Live stage=%s result=%s exception=%s", stage, kind, type(error).__name__)
        if ws.client_state.name == "CONNECTED":
            close_code = 1013 if stage != "stream" and kind == "TRANSPORT" else 1011
            await ws.close(close_code, f"{stage}/{kind}: {reason}")
    finally:
        case.busy = False
