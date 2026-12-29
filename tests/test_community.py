from starlette.datastructures import State
import pytest
from fastapi.testclient import TestClient

from backend import community, main

BASE = "/api/community/"
REPORT = dict(domain="Example.COM.", category="phishing", consent=True)


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(main.app, "state", State({"community_db": tmp_path / "data" / "test.db"}))
    monkeypatch.setattr(community, "events", community.deque())
    with TestClient(main.app) as client:
        yield client


def test_repository(api):
    assert api.get(BASE+"recent").json() == []
    assert api.post(BASE+"lookup", json={"domain":"example.com"}).json()["count"] == 0
    first = api.post(BASE+"report", json=REPORT).json()
    assert first["domain"] == "example.com" and first["status"] == "unverified"
    assert set(first) == {"domain","category","count","first_reported","last_reported","status"}
    assert api.post(BASE+"report", json=dict(REPORT, domain="example.com")).status_code == 409
    community.events.clear()
    assert api.post(BASE+"report", json=REPORT).json()["count"] == 2
    recent = api.get(BASE+"recent")
    assert len(recent.json()) == 1 and "no-store" in recent.headers["cache-control"]
    assert api.post(BASE+"lookup", json={"domain":"example.com"}).json() == recent.json()[0]
    assert api.get("/api/risk").json()["score"] is None


@pytest.mark.parametrize("change", [
    {"consent":False},{"consent":1},{"category":"invented"},{"message":"synthetic-marker"},
    {"domain":"a.com'; DROP TABLE threats;--"},{"domain":"https://example.com/synthetic-marker"},
    {"domain":"example.com?token=synthetic-marker"},{"domain":"123-456-7890.com"},
    {"domain":"otp1234.com"},{"domain":"127.0.0.1"},{"domain":"localhost"},
])
def test_rejection(api, change):
    response = api.post(BASE+"report", json={**REPORT, **change})
    assert response.status_code in (403,422) and "synthetic-marker" not in response.text
    assert not main.app.state.community_db.exists()


def test_limit(api):
    for i in range(6):
        result = api.post(BASE+"report", json=dict(REPORT,domain=f"example{i}.com"))
        assert result.status_code == (200 if i < 5 else 429)


def test_pwa(api):
    manifest = api.get("/app/manifest.webmanifest").json()
    assert manifest["scope"] == manifest["start_url"] == "/app/"
    assert manifest["share_target"]["method"] == "POST"
    for icon in manifest["icons"]:
        assert api.get("/app/"+icon["src"]).content.startswith(b"\x89PNG")
    assert api.get("/app/sw.js").status_code == 200
    assert "no-store" in api.get("/api/risk").headers["cache-control"]


def test_agent_reads_only_recent_manual_count(api):
    from backend.agent_tools import execute
    from backend.session_manager import COOKIE, Case, sessions
    api.post(BASE+"report", json=REPORT)
    api.post(BASE+"lookup", json={"domain":"example.com"})
    case = sessions.items[api.cookies[COOKIE]]
    result = execute(case, "lookup_community", {})
    assert result["count"] == 1 and result["status"] == "unverified"
    assert "example.com" not in str(result)
    with pytest.raises(ValueError):
        execute(case, "lookup_community", {"domain":"example.com"})
    case.community_until = 0
    for other in (case, Case()):
        assert execute(other, "lookup_community", {})["status"] == "unknown"
