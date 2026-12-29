"""Bridge bounded binary audio frames and transcript events for one browser."""
import asyncio
import time

from fastapi import WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

from .agent import instructions, observe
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


async def downstream(ws, session, case):
    budget = ToolBudget()
    spoken = ""
    warned = False
    while True:
        received = False
        async for event in session.receive():
            received = True
            if event.tool_call:
                responses = budget.run(case, event.tool_call.function_calls)
                await session.send_tool_response(function_responses=responses)
            content = event.server_content
            if content and content.input_transcription and content.input_transcription.text:
                spoken = (spoken + content.input_transcription.text)[-2000:]
                # Wait for the complete turn before interpreting a short yes/no answer.
                if spoken.casefold().strip(" .!?") not in {"yes", "no", "avunu", "ledu", "అవును", "లేదు", "కాదు"}:
                    observe(case, spoken)
            if content and content.turn_complete and case.pending and spoken:
                observe(case, spoken)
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
                spoken = ""
                missing = case.incident.missing()
                case.pending = missing[0] if missing and case.history else None
                await ws.send_json({"type": "turn"})
        if not received:
            raise ConnectionError()


async def bridge(ws, session, case):
    tasks = [asyncio.create_task(upstream(ws, session)),
             asyncio.create_task(downstream(ws, session, case))]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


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
    try:
        async with asyncio.timeout(300):
            async with genai.Client(api_key=key, vertexai=False).aio as client:
                async with client.live.connect(model=settings.live_model, config=config) as session:
                    await ws.send_json({"type": "ready"})
                    await bridge(ws, session, case)
    except WebSocketDisconnect:
        return
    except Exception as error:
        reason = "Voice unavailable. Check the connection or try text."
        if isinstance(error, TimeoutError):
            reason = "Voice session timed out. Start again."
        elif getattr(error, "code", None) == 429 or "RESOURCE_EXHAUSTED" in str(error) or "quota" in str(error).lower():
            reason = "Voice quota reached. Try later."
        elif isinstance(error, ValueError):
            reason = "Invalid voice data or tool request. Restart voice."
        await ws.close(1011, reason)
    finally:
        case.busy = False
