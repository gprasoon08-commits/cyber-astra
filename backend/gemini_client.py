import asyncio

import httpx2 as httpx
from google import genai
from google.genai import errors, types

from .config import Settings
from .prompts import LANGUAGES, SYSTEM
from .schemas import ChatRequest


class GeminiError(Exception):
    """Only fixed, public messages may cross the provider boundary."""

    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status


async def generate(chat: ChatRequest, settings: Settings, image: types.Part | None = None) -> str:
    key = settings.api_key.get_secret_value()
    instruction = f"{SYSTEM}\nReply in {LANGUAGES[chat.language]}."
    try:
        async with asyncio.timeout(20):
            async with genai.Client(
                api_key=key, vertexai=False,
                http_options=types.HttpOptions(timeout=15000),
            ).aio as client:
                result = await client.models.generate_content(
                    model=settings.model,
                    contents=[chat.message, image] if image else chat.message,
                    config=types.GenerateContentConfig(system_instruction=instruction),
                )
                answer = result.text
    except errors.APIError as error:
        if error.code in (401, 403) or error.code == 400 and "API_KEY_INVALID" in str(error):
            raise GeminiError(503, "Check Gemini credentials and access.") from None
        if error.code == 429:
            raise GeminiError(429, "Gemini quota or rate limit reached. Retry later.") from None
        if error.code in (408, 504):
            raise GeminiError(504, "Gemini timed out.") from None
        raise GeminiError(502, "Gemini request failed. Check model and settings.") from None
    except (TimeoutError, httpx.TimeoutException):
        raise GeminiError(504, "Gemini timed out.") from None
    except (httpx.RequestError, OSError):
        raise GeminiError(503, "Cannot reach Gemini.") from None
    except Exception:
        raise GeminiError(502, "Gemini response unavailable.") from None

    if not isinstance(answer, str) or not answer.strip() or key in answer:
        raise GeminiError(502, "No usable Gemini reply.")
    return answer.strip()
