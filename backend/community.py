"""Consent-only, unverified community signals. No provider or model access."""
import re
import sqlite3
import time
from collections import deque
from contextlib import closing, contextmanager
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StrictBool, field_validator

from .session_manager import browser_case
from .incident_schema import Category
from .threat_intel.service import validate

router = APIRouter(prefix="/api/community")
lock = Lock()
events = deque()


class Domain(BaseModel, extra="forbid"):
    domain: str = Field(max_length=254)

    @field_validator("domain")
    @classmethod
    def normalize(cls, value):
        if not value.isascii() or "/" in value:
            raise ValueError()
        host = value.strip().lower().removesuffix(".")
        validate("https://" + host)
        if len(re.findall(r"\d", host)) >= 5 or re.search(r"otp|password|pin\d", host):
            raise ValueError()
        return host


class Report(Domain):
    category: Category
    consent: StrictBool


@contextmanager
def database(request):
    path = request.app.state.community_db
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=2)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("""CREATE TABLE IF NOT EXISTS threats (
                domain TEXT PRIMARY KEY, category TEXT NOT NULL,
                count INTEGER NOT NULL DEFAULT 1,
                first_reported TEXT DEFAULT CURRENT_TIMESTAMP,
                last_reported TEXT DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'unverified' CHECK(status='unverified'))""")
            yield db
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "Community repository unavailable.") from None


def limit(request, domain=None):
    # Only keep rate-limit keys in memory for one minute.
    now = time.monotonic()
    peer = request.client.host if request.client else "local"
    with lock:
        while events and events[0][0] <= now - 60:
            events.popleft()
        previous = [d for _, ip, d in events if ip == peer]
        if len(events) >= 600 or len(previous) >= 60 or (domain and sum(map(bool, previous)) >= 5):
            raise HTTPException(429, "Please try again in a minute.")
        if domain and domain in previous:
            raise HTTPException(409, "Already reported recently.")
        events.append((now, peer, domain))


@router.post("/report")
def report(data: Report, request: Request):
    if not data.consent or request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Explicit consent required.")
    limit(request, data.domain)
    with database(request) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT count(*) FROM threats").fetchone()[0] >= 10000:
            raise HTTPException(429, "Repository full.")
        db.execute("""INSERT INTO threats(domain,category) VALUES (?,?)
            ON CONFLICT(domain) DO UPDATE SET count=min(count+1,9999),
            last_reported=CURRENT_TIMESTAMP""", (data.domain, data.category))
        return dict(db.execute("SELECT * FROM threats WHERE domain=?", (data.domain,)).fetchone())


@router.post("/lookup")
def lookup(data: Domain, request: Request, case=Depends(browser_case)):
    limit(request)
    with database(request) as db:
        row = db.execute("SELECT * FROM threats WHERE domain=?", (data.domain,)).fetchone()
        # Share only the count from this citizen's explicit lookup with the agent.
        case.community_count = row["count"] if row else 0
        case.community_until = time.monotonic() + 180
        return dict(row) if row else {"count": 0, "status": "unknown"}


@router.get("/recent")
def recent(request: Request):
    limit(request)
    with database(request) as db:
        return [dict(row) for row in db.execute(
            "SELECT * FROM threats ORDER BY last_reported DESC, rowid DESC LIMIT 10")]
