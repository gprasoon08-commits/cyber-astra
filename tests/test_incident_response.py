import pytest
from fastapi.testclient import TestClient
from google.genai import types

from backend import main
from backend.agent_tools import ToolBudget
from backend.incident_response import dashboard
from backend.incident_schema import Update
from backend.session_manager import Case


def test_text_emergency_and_review():
    with TestClient(main.app) as client:
        reply = client.post("/api/chat", json={"message": "I lost money via UPI after an SMS", "language": "english"})
        assert reply.status_code == 200 and "1930" in reply.json()["response"]
        result = client.get("/api/risk").json()
        first = result["plan"]["immediate"][0]
        assert "bank" in first and "1930" in first
        assert all(word in result["draft"] for word in ("review required", "upi payment", "sms", "Yes [add amount]"))
        client.delete("/api/session")
        assert "upi payment" not in client.get("/api/risk").json()["draft"]


def test_no_model_loss_or_history_in_draft():
    case = Case()
    case.history.append("fictional receipt for 500")
    case.apply(Update(lost_money=True, shared=True, category="job", channel="call"), inferred=True)
    draft = dashboard(case).draft
    assert "job" not in draft and "call" not in draft
    assert "500" not in draft and "Credentials exposed" not in draft
    for key in ("Financial loss", "Date", "Actions already taken"):
        assert key + ": [add if known]" in draft
    case.confirm(shared=True)
    assert "change passwords" in " ".join(dashboard(case).plan["immediate"])


def test_current_evidence_only():
    status = "SUSPICIOUS_INDICATORS_FOUND"
    case = Case(evidence={"status": status, "findings": [{"provider": "VirusTotal", "status": status}]},
                evidence_until=float("inf"))
    assert "VirusTotal" in dashboard(case).draft
    assert "warning" in dashboard(case).plan["evidence"][-1]
    case.evidence_until = 0
    assert "VirusTotal" not in dashboard(case).draft


@pytest.mark.parametrize("name,key", [("generate_action_plan","immediate"), ("generate_complaint_draft","draft")])
def test_text_tools(name, key):
    call = types.FunctionCall(name=name, args={})
    budget = ToolBudget()
    assert key in budget.run(Case(), [call], text=True)[0].response
    call.args = {"amount": 500}
    with pytest.raises(ValueError):
        budget.run(Case(), [call], text=True)
