"""Bridge bounded binary audio frames and transcript events for one browser."""
import asyncio
import time

from fastapi import WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types
from websockets.exceptions import ConnectionClosed

from .agent import instructions, observe, reports_loss
from .agent_tools import EMERGENCY, TOOLS, ToolBudget
from .prompts import LANGUAGES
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


def voice_error(error):
    """Translate provider failures without echoing raw messages, keys or transcripts."""
    code = getattr(error, "code", None)
    if isinstance(error, ConnectionClosed):
        code = error.rcvd.code if error.rcvd else 1006
    detail = str(error).lower()
    if code == 429 or any(word in detail for word in ("quota", "resource_exhausted", "rate limit")):
        return "Voice quota reached. Check Gemini Live quota or try later."
    if code in (401, 403) or "api key" in detail or "permission_denied" in detail:
        return "Gemini Live access denied. Check the server API key and its permissions."
    if code in (404, 1008) or "not found" in detail:
        return "Gemini Live access or model unavailable. Check GEMINI_LIVE_MODEL and account access."
    if code in (400, 1007):
        return "Gemini rejected the Live settings or audio. Check GEMINI_LIVE_MODEL."
    if isinstance(error, TimeoutError):
        return "Voice timed out. Start again."
    if isinstance(error, ValueError):
        return "Invalid voice data or too many tool calls. Restart voice."
    return "Gemini Live disconnected. Check your connection and restart voice."


class SpokenTurn:
    """Hold only the current transcription. Commit short answers even on early stop."""
    def __init__(self, case):
        self.case = case
        self.text = ""

    def append(self, chunk):
        self.text = (self.text + chunk)[-2000:]
        # Detect urgent reports immediately without treating a partial 'yes' as final.
        if not self.case.incident.lost_money and reports_loss(self.text):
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
            if case.incident.lost_money and not warned:
                await ws.send_json({"type": "assistant", "text": EMERGENCY[case.language]})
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
        await asyncio.gather(*tasks, return_exceptions=True)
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
        await ws.close(1008, "Voice is not configured. Check the server settings.")
        return
    _, case = sessions.get(ws.cookies.get(COOKIE))
    if case.busy:
        await ws.close(1008, "Finish the current turn first.")
        return
    case.language = language
    instruction = LANGUAGES[language] if language != "tenglish" else "natural spoken Telugu mixed with English"
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"], input_audio_transcription={},
        output_audio_transcription={}, tools=TOOLS,
        system_instruction=instructions(case, instruction, live=True),
    )
    case.busy = True
    ready = False
    try:
        async with asyncio.timeout(300):
            async with genai.Client(api_key=key, vertexai=False).aio as client:
                for attempt in range(2):
                    ready = False
                    try:
                        async with client.live.connect(model=settings.live_model, config=config) as session:
                            ready = True
                            await ws.send_json({"type": "ready", "tools": bool(config.tools)})
                            await bridge(ws, session, case)
                            return
                    except Exception as error:
                        # Retry only a rejected setup, never replay audio or retry auth/quota errors.
                        if (attempt or ready or getattr(error, "code", None) not in (400, 1007)
                                or any(x in str(error).lower() for x in ("quota", "api key"))):
                            raise
                        config = config.model_copy(update={
                            "tools": None,
                            "system_instruction": instructions(case, instruction, live=True)
                            + " Tool calls are unavailable. Use the supplied summary and respond directly."
                        })
    except WebSocketDisconnect:
        return
    except Exception as error:
        if ws.client_state.name == "CONNECTED":
            reason = voice_error(error)
            if reason.startswith("Gemini Live disconnected") and not ready:
                reason = "Gemini Live could not start. Check your network and Live model access."
            await ws.close(1011, reason)
    finally:
        case.busy = False
