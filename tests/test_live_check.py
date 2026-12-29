import asyncio
import json
import socket
import ssl

import pytest
from google.genai import live
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

from backend import live_check
from backend.live import diagnose


@pytest.mark.parametrize("error,kind", [
    (TimeoutError("secret"), "TIMEOUT"), (socket.gaierror("secret"), "DNS"),
    (ssl.SSLError("secret"), "TLS"), (ValueError("API_KEY_INVALID secret"), "AUTH"),
    (TypeError("secret"), "SDK"), (RuntimeError("secret"), "UNKNOWN"),
])
def test_sanitized(error, kind):
    code, message = diagnose(error)
    assert code == kind and "secret" not in message


def test_real_sdk_loopback(monkeypatch, capsys):
    """Use real WebSocket framing and SDK serialization against a local stub."""
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-secret")
    monkeypatch.setenv("GEMINI_LIVE_MODEL", "gemini-3.1-flash-live-preview")
    monkeypatch.setattr(live_check.logging, "disable", lambda level: None)
    setups = []

    async def server(ws):
        setups.append(json.loads(await ws.recv())["setup"])
        await ws.send(json.dumps({"setupComplete":{"sessionId":"synthetic"}}))
        await ws.wait_closed()

    async def run():
        async with serve(server, "127.0.0.1", 0) as listener:
            port = listener.sockets[0].getsockname()[1]
            monkeypatch.setattr(live, "ws_connect", lambda *args, **kw:
                                connect(f"ws://127.0.0.1:{port}", proxy=None))
            assert await live_check.check() == 0

    asyncio.run(run())
    assert "synthetic-secret" not in capsys.readouterr().out
    assert len(setups) == 2 and "tools" not in setups[0]
    assert "check_url_reputation" in str(setups[1]["tools"])
