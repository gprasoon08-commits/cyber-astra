from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from google.genai.models import AsyncModels

from backend import main
from backend.agent import observe
from backend.agent_tools import execute
from backend.config import load_settings
from backend.risk_engine import assess
from backend.risk_rules import band
from backend.session_manager import Case

NO = dict(shared=False, lost_money=False, request=False, ongoing=False, takeover=False)


@pytest.mark.parametrize("points,level", [
    (0,"LOW"), (24,"LOW"), (25,"MEDIUM"), (49,"MEDIUM"),
    (50,"HIGH"), (74,"HIGH"), (75,"CRITICAL"), (100,"CRITICAL"),
])
def test_boundaries(points, level):
    assert band(points) == level


@pytest.mark.parametrize("bad", [-1, 101, 1.5, True, "75"])
def test_invalid_points(bad):
    with pytest.raises(ValueError):
        band(bad)


def test_reassessment():
    case = Case()
    assert assess(case).score is None
    case.confirm(**NO)
    assert assess(case).level == "LOW"
    case.confirm(shared=True)
    assert assess(case).score == 25 and assess(case).level == "MEDIUM"
    case.confirm(ongoing=True, request=True)
    assert assess(case).level == "HIGH" and assess(case).score == 50
    case.confirm(lost_money=True)
    result = assess(case)
    assert result.level == "CRITICAL" and result.score == 80 and result.emergency_override
    case.confirm(lost_money=False)
    assert assess(case).emergency_override


def test_no_low_from_partial():
    case = Case()
    case.confirm(request=True)
    result = assess(case)
    assert result.status == "INSUFFICIENT_DATA" and result.level is None
    assert "shared" in result.missing and result.completeness == "1/5"


@pytest.mark.parametrize("text,points", [
    ("I lost money",30), ("I noticed an unauthorized transaction",30),
    ("Someone took over my account",25),
])
def test_override(text, points):
    case = Case()
    observe(case, text)
    result = assess(case)
    assert result.score == points and result.level == "CRITICAL"
    assert result.emergency_override and "1930" in result.actions[0]


def test_combined_reports_and_expiry():
    case = Case(link_seen=True)
    case.confirm(**NO)
    assert assess(case).score is None
    case.evidence_until = 100
    def reports(a,b):
        case.evidence = {"status":a, "findings":[
            {"provider":"VirusTotal","status":a},
            {"provider":"Google Safe Browsing","status":b}]}
        return assess(case, now=50)
    for s in ["NO_KNOWN_THREAT_FOUND","INSUFFICIENT_DATA","PROVIDER_UNAVAILABLE"]:
        assert reports(s,s).score is None
    case.confirm(request=True)
    assert reports("SUSPICIOUS_INDICATORS_FOUND","PROVIDER_UNAVAILABLE").score == 25
    assert reports("MALICIOUS_INDICATORS_FOUND","NO_KNOWN_THREAT_FOUND").score == 35
    case.confirm(shared=True, takeover=True, lost_money=True, ongoing=True)
    result = reports("MALICIOUS_INDICATORS_FOUND","MALICIOUS_INDICATORS_FOUND")
    assert result.score == 100 and sum(f.points for f in result.factors)==100
    assert assess(case, now=100).score == 80


def test_model_cannot_supply_points():
    case = Case()
    execute(case, "update_incident_context", {"lost_money":True, "shared":True})
    result = execute(case, "assess_fraud_risk", {})
    assert result["score"] is None and not result["emergency_override"]
    assert any(row["source"]=="AI" for row in result["factors"])
    case.confirm(**NO)
    execute(case,"update_incident_context",{"shared":True})
    assert assess(case).score == 0 and not case.incident.shared
    with pytest.raises(ValueError):
        execute(case, "assess_fraud_risk", {"score":100})


@pytest.mark.parametrize("language,word", [("telugu","డబ్బు"), ("english","Reported"), ("tenglish","Money")])
def test_dashboard_session(language,word):
    with TestClient(main.app) as first, TestClient(main.app) as other:
        result = first.post("/api/risk", json={"facts":{"lost_money":True},"language":language}).json()
        assert word in result["explanation"]
        assert result["score"] == 30 and result["emergency_override"]
        assert other.get("/api/risk").json()["score"] is None
        first.delete("/api/session")
        assert first.get("/api/risk").json()["score"] is None


@pytest.mark.parametrize("facts", [{"score":42}, {"shared":"yes"}, {"session_id":"fake"}, {}, {"pin":"dummy"}])
def test_invalid_confirmation(facts):
    with TestClient(main.app) as client:
        assert client.post("/api/risk",json={"language":"english","facts":facts}).status_code==422


def test_agent_cycle(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY","synthetic")
    monkeypatch.setenv("GEMINI_MODEL","synthetic-model")
    monkeypatch.setattr(main,"settings",load_settings())
    def response(part):
        return types.GenerateContentResponse(candidates=[types.Candidate(
            content=types.Content(role="model",parts=[part]))])
    model = AsyncMock(side_effect=[
        response(types.Part(function_call=types.FunctionCall(name="assess_fraud_risk",args={}))),
        response(types.Part(text="Your risk score is 99/100."))])
    monkeypatch.setattr(AsyncModels,"generate_content",model)
    with TestClient(main.app) as client:
        r = client.post("/api/chat",json={"message":"I shared my password","language":"english"})
        assert r.is_success and "99" not in r.text
        result = model.await_args.kwargs["contents"][-1].parts[0].function_response.response
        assert result["score"] == client.get("/api/risk").json()["score"] == 25


def test_live_tool_before_turn_complete(monkeypatch):
    import asyncio
    from contextlib import asynccontextmanager
    from google.genai.live import AsyncLive

    monkeypatch.setenv("GEMINI_API_KEY","synthetic")
    monkeypatch.setenv("GEMINI_LIVE_MODEL","synthetic-live")
    monkeypatch.setattr(main,"settings",load_settings())
    results = []

    class Stream:
        async def receive(self):
            yield types.LiveServerMessage(server_content=types.LiveServerContent(
                input_transcription={"text":"I shared my password"}))
            yield types.LiveServerMessage(tool_call=types.LiveServerToolCall(function_calls=[
                types.FunctionCall(name="assess_fraud_risk", args={}, id="assessment")]))
            yield types.LiveServerMessage(server_content=types.LiveServerContent(turn_complete=True))
            await asyncio.sleep(10)

        async def send_tool_response(self, function_responses):
            results.extend(function_responses)

    @asynccontextmanager
    async def connect(self, model, config):
        assert "assess_fraud_risk" in str(config.tools)
        yield Stream()

    monkeypatch.setattr(AsyncLive, "connect", connect)
    with TestClient(main.app, base_url="http://localhost") as client:
        client.post("/api/session")
        with client.websocket_connect("ws://localhost/api/voice?language=english",
                                      headers={"origin":"http://localhost"}) as ws:
            assert ws.receive_json()["type"] == "ready"
            assert ws.receive_json()["type"] == "user"
            assert ws.receive_json()["type"] == "turn"
        assert results[0].response["score"] == 25
        assert client.get("/api/risk").json()["score"] == 25
