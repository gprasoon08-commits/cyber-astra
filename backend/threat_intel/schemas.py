"""Structured facts only. Never forward provider prose to the citizen or Gemini."""
from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, StrictBool, StrictInt, field_validator

from ..schemas import Language


class Status(StrEnum):
    MALICIOUS = "MALICIOUS_INDICATORS_FOUND"
    SUSPICIOUS = "SUSPICIOUS_INDICATORS_FOUND"
    NONE = "NO_KNOWN_THREAT_FOUND"
    UNKNOWN = "INSUFFICIENT_DATA"
    DOWN = "PROVIDER_UNAVAILABLE"


class Lookup(BaseModel, extra="forbid"):
    message: str = Field(min_length=1, max_length=1800)
    language: Language
    consent: StrictBool = False


class Counts(BaseModel):
    malicious: StrictInt
    suspicious: StrictInt
    harmless: StrictInt
    undetected: StrictInt

    @field_validator("*")
    @classmethod
    def count(cls, value):
        if not 0 <= value <= 100000:
            raise ValueError("Invalid count")
        return value


class Finding(BaseModel):
    provider: Literal["VirusTotal", "Google Safe Browsing"]
    status: Status
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    report_available: bool | None = None
    analysis_at: datetime | None = None
    counts: Counts | None = None
    categories: list[str] = Field(default_factory=list)
    error: str | None = None


class Evidence(BaseModel):
    status: Status
    findings: list[Finding]
    valid_for: float = Field(default=0, exclude=True)
