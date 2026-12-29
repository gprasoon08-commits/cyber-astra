"""Run python -m backend.live_check in the same environment as Uvicorn."""
import asyncio
import logging
import sys
from importlib.metadata import version

from google import genai
from google.genai import types

from .config import load_settings
from .live import connect_live, diagnose, live_config
from .session_manager import Case


async def check():
    logging.disable(logging.CRITICAL)
    settings = load_settings()
    key = settings.api_key.get_secret_value()
    print("Python", sys.version.split()[0], "google-genai", version("google-genai"),
          "websockets", version("websockets"))
    print("Key present:", bool(key), "Live model present:", bool(settings.live_model))
    if not key or not settings.live_model:
        print("CONFIG: Set GEMINI_API_KEY and GEMINI_LIVE_MODEL in the project .env or this shell.")
        return 2
    if not settings.live_model.startswith(("gemini-", "models/gemini-")):
        print("MODEL: Use the Live model ID from AI Studio, for example gemini-live-1.")
        return 2
    stage = "client"
    try:
        async with genai.Client(api_key=key, vertexai=False, http_options={"api_version": "v1beta"}).aio as client:
            for stage, config in [
                ("minimal audio", types.LiveConnectConfig(response_modalities=["AUDIO"])),
                ("app with transcripts and tools", live_config(Case(), settings.live_model)),
            ]:
                async with connect_live(client, settings.live_model, config, recover=False):
                    print("READY:", stage)
        print("Both handshakes passed. No microphone or playback was tested.")
        return 0
    except Exception as exc:
        print("FAILED:", stage, type(exc).__name__, *diagnose(exc))
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(check()))
