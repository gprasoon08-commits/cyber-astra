from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient
from google.genai import errors
from google.genai.models import AsyncModels

from backend import main
from backend.config import load_settings
from backend.prompts import LANGUAGES

KEY = "synthetic-secret-for-tests"
DATA = {"message": "Synthetic bank alert", "language": "english"}


@pytest.fixture(autouse=True)
def sdk(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setattr(main, "settings", load_settings())
    mock = AsyncMock(return_value=SimpleNamespace(text="Example reply"))
    monkeypatch.setattr(AsyncModels, "generate_content", mock)
    return mock


@pytest.fixture
def client():
    with TestClient(main.app) as api:
        yield api


def test_info(client, sdk):
    assert client.get("/").json()["name"] == "Cyber Astra API"
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/api/status").json() == {
        "credentials_configured": True, "model_configured": True, "connectivity": "unverified"
    }
    sdk.assert_not_called()


@pytest.mark.parametrize("name", ["GEMINI_API_KEY", "GEMINI_MODEL"])
def test_missing(client, sdk, monkeypatch, name):
    monkeypatch.setenv(name, " ")
    monkeypatch.setattr(main, "settings", load_settings())
    res = client.post("/api/chat", json=DATA)
    assert res.status_code == 503 and name in res.text and KEY not in res.text
    assert client.get("/api/status").json()["credentials_configured"] == (name != "GEMINI_API_KEY")
    sdk.assert_not_called()


@pytest.mark.parametrize("language", LANGUAGES)
def test_chat(client, sdk, language):
    res = client.post("/api/chat", json=dict(DATA, language=language))
    assert res.json() == {"success": True, "response": "Example reply", "language": language}
    args = sdk.await_args.kwargs
    assert args["model"] == "test-model" and args["contents"] == DATA["message"]
    assert LANGUAGES[language] in args["config"].system_instruction


@pytest.mark.parametrize("change", [
    {"message": ""}, {"message": "  "}, {"message": "a"*2001}, {"message": None},
    {"language": "other"}, {"unexpected": KEY},
])
def test_invalid(client, sdk, change):
    res = client.post("/api/chat", json={**DATA, **change})
    assert res.status_code == 422 and KEY not in res.text
    sdk.assert_not_called()


def test_body_limit(client, sdk):
    res = client.post("/api/chat", content=iter([b" " * 33000, b"{}"]),
                      headers={"Content-Type": "application/json"})
    assert res.status_code == 413
    sdk.assert_not_called()


@pytest.mark.parametrize("failure,code", [
    (errors.APIError(403, {"message": KEY}), 503),
    (errors.APIError(429, {"message": KEY}), 429),
    (errors.APIError(500, {"message": KEY}), 502),
    (httpx.ConnectError(KEY), 503), (TimeoutError(KEY), 504), (ValueError(KEY), 502),
])
def test_errors(client, sdk, failure, code, caplog):
    sdk.side_effect = failure
    res = client.post("/api/chat", json=DATA)
    assert res.status_code == code
    assert KEY not in res.text + caplog.text
    assert DATA["message"] not in res.text + caplog.text


@pytest.mark.parametrize("text", [None, "   ", 42, KEY])
def test_invalid_reply(client, sdk, text):
    sdk.return_value = SimpleNamespace(text=text)
    res = client.post("/api/chat", json=DATA)
    assert res.status_code == 502 and KEY not in res.text
