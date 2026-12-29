"""Temporary case summaries, indexed by unpredictable, server-issued cookies."""
import asyncio
from contextlib import asynccontextmanager, suppress
import secrets
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field

from fastapi import Request, Response

from .risk_schema import Facts
from .incident_schema import Incident, Update

COOKIE = "astra_case"
TTL = 1200


@dataclass
class Case:
    language: str = "english"
    incident: Incident = field(default_factory=Incident)
    history: deque = field(default_factory=lambda: deque(maxlen=10))
    tools: deque = field(default_factory=lambda: deque(maxlen=16))
    pending: str | None = None
    touched: float = 0
    busy: bool = False
    evidence: dict | None = None
    evidence_until: float = 0

    reported: Facts = field(default_factory=Facts)
    inferred: set = field(default_factory=set)
    link_seen: bool = False
    community_count: int | None = None
    community_until: float = 0

    def confirm(self, **answers):
        changes = Facts.model_validate(answers).model_dump(exclude_none=True)
        for key in ("lost_money", "takeover"):
            if getattr(self.reported, key):
                changes.pop(key, None)
        self.reported = self.reported.model_copy(update=changes)
        common = {k: v for k, v in changes.items() if k in ("shared", "lost_money", "ongoing")}
        if common:
            self.apply(Update(**common))

    def apply(self, update: Update, *, inferred=False):
        changes = update.model_dump(exclude_none=True)
        # Keep model-only labels out of citizen complaint drafts.
        for key in changes.keys() & {"category", "channel"}:
            if not inferred:
                self.inferred.discard(key)
            elif changes[key] != getattr(self.incident, key):
                self.inferred.add(key)
        if inferred:
            self.inferred.update(changes.keys() & {"shared", "lost_money", "ongoing"})
            if "requested" in changes or changes.get("category") in {"impersonation", "digital_arrest"}:
                self.inferred.add("request")
            for key in self.reported.model_dump(exclude_none=True):
                changes.pop(key, None)
        # A later model call must not silently cancel urgent guidance.
        if self.incident.lost_money and inferred:
            changes.pop("lost_money", None)
        self.incident = self.incident.model_copy(update=changes)
        if changes:
            self.history.append(changes)
        if self.pending in changes:
            self.pending = None

    def context(self):
        return {"language": self.language, "provisional": True,
                "facts": self.incident.model_dump(exclude_none=True),
                "missing": self.incident.missing(), "last_question": self.pending,
                "recent_updates": list(self.history), "tools": list(self.tools)}


class Sessions:
    def __init__(self, limit=256):
        self.items = OrderedDict()
        self.limit = limit

    def expire(self):
        cutoff = time.monotonic() - TTL
        while self.items and next(iter(self.items.values())).touched <= cutoff:
            self.items.popitem(last=False)

    def get(self, token):
        self.expire()
        case = self.items.pop(token, None)
        if case is None:
            token, case = secrets.token_urlsafe(32), Case()
        case.touched = time.monotonic()
        self.items[token] = case
        if len(self.items) > self.limit:
            self.items.popitem(last=False)
        return token, case


sessions = Sessions()


async def browser_case(request: Request, response: Response) -> Case:
    token, case = sessions.get(request.cookies.get(COOKIE))
    response.set_cookie(COOKIE, token, httponly=True, secure=request.url.scheme == "https",
                        samesite="strict", max_age=TTL)
    response.headers["Cache-Control"] = "no-store"
    return case

@asynccontextmanager
async def lifespan(app):
    async def cleanup():
        while True:
            await asyncio.sleep(60)
            sessions.expire()

    task = asyncio.create_task(cleanup())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
