import asyncio
from contextlib import asynccontextmanager
from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from google.genai.live import AsyncLive
from google.genai.models import AsyncModels
from PIL import Image
from starlette.websockets import WebSocketDisconnect

from backend import main
from backend.config import load_settings


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("VIRUSTOTAL_API_KEY", "")
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-key")
    monkeypatch.setenv("GEMINI_LIVE_MODEL", "synthetic-live")
    monkeypatch.setenv("GEMINI_MODEL", "synthetic-text")
    monkeypatch.setattr(main, "settings", load_settings())
    mock = AsyncMock()
    mock.return_value.text = "Synthetic reply"
    monkeypatch.setattr(AsyncModels, "generate_content", mock)
    with TestClient(main.app, base_url="http://localhost") as client:
        yield client, mock


def test_assets(api):
    client, _ = api
    for asset in ("", "style.css", "app.js", "voice.js", "capture.js"):
        response = client.get("/app/" + asset)
        assert response.status_code == 200 and "synthetic-key" not in response.text
    assert client.get("/app/.env").status_code == 404


@pytest.mark.parametrize("url", ["javascript:alert(0)", "abc", "ftp://example.invalid", "https://u:p@example.invalid"])
def test_invalid_link(api, url):
    client, mock = api
    assert client.post("/api/link", json={"message":url,"language":"english"}).status_code == 422
    mock.assert_not_called()


def test_link_without_provider_is_private(api):
    client, mock = api
    url = "https://example.com/kyc"
    assert client.post("/api/link", json={"message":url,"language":"telugu","consent":True}).is_success
    mock.assert_not_called()  # No configured provider, so no URL goes to Gemini.


@pytest.mark.parametrize("mime,raw,code", [
    ("text/html", b"<script>", 415), ("image/png", b"fake", 422),
    ("image/jpeg", b"x" * 3145729, 413),
])
def test_invalid_image(api, mime, raw, code):
    client, mock = api
    response = client.post("/api/screenshot?language=english", content=raw, headers={"content-type":mime})
    assert response.status_code == code
    mock.assert_not_called()


def test_image(api):
    client, mock = api
    data = BytesIO()
    Image.new("RGB", (10,10)).save(data, "PNG")
    res = client.post("/api/screenshot?language=tenglish", content=data.getvalue(),
                      headers={"content-type":"image/png"})
    assert res.json()["language"] == "tenglish"
    assert mock.await_args.kwargs["contents"][1].inline_data.mime_type == "image/jpeg"


class Echo:
    def __init__(self):
        self.frames = asyncio.Queue()

    async def send_realtime_input(self, audio):
        assert audio.mime_type == "audio/pcm;rate=16000"
        await self.frames.put(audio.data)

    async def receive(self):
        frame = await self.frames.get()
        yield types.LiveServerMessage(server_content=types.LiveServerContent(
            input_transcription={"text":"Test input"}, output_transcription={"text":"Test reply"},
            model_turn=types.Content(parts=[types.Part.from_bytes(data=frame, mime_type="audio/pcm;rate=24000")]),
            turn_complete=True))


@asynccontextmanager
async def fake_connect(self, *, model, config):
    assert model == "synthetic-live" and config.input_audio_transcription is not None
    yield Echo()


@pytest.mark.parametrize("language", ["telugu", "english", "tenglish"])
def test_voice(api, monkeypatch, language):
    monkeypatch.setattr(AsyncLive, "connect", fake_connect)
    with api[0].websocket_connect("ws://localhost/api/voice?language="+language,
                                 headers={"origin":"http://localhost"}) as ws:
        assert ws.receive_json()["type"] == "ready"
        for frame in [bytes(1280), bytes(640)]:
            ws.send_bytes(frame)
            assert ws.receive_json()["type"] == "user"
            assert ws.receive_json()["type"] == "assistant"
            assert ws.receive_bytes() == frame
            assert ws.receive_json()["type"] == "turn"
        ws.send_bytes(b"x")
        with pytest.raises(WebSocketDisconnect):
            ws.receive_bytes()


def test_foreign_origin(api):
    with pytest.raises(WebSocketDisconnect):
        with api[0].websocket_connect("ws://localhost/api/voice?language=english",
                                      headers={"origin":"https://example.invalid"}):
            pytest.fail("Unexpected connection")
