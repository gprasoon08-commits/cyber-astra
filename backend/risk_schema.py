"""Risk inputs allow yes/no facts only. Model output cannot set these fields."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, model_validator

from .schemas import Language


class Facts(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    shared: bool | None = None
    lost_money: bool | None = None
    request: bool | None = None
    ongoing: bool | None = None
    takeover: bool | None = None


class Confirmation(BaseModel, extra="forbid"):
    language: Language
    facts: Facts

    @model_validator(mode="after")
    def require_answer(self):
        if not self.facts.model_dump(exclude_none=True):
            raise ValueError("Select at least one answer")
        return self


class Factor(BaseModel):
    key: str
    points: int
    source: Literal["citizen", "provider", "AI", "unknown"]
    evidence: str


class Assessment(BaseModel):
    score: int | None
    level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] | None
    status: Literal["ASSESSED", "INSUFFICIENT_DATA"]
    factors: list[Factor]
    missing: list[str]
    completeness: str
    emergency_override: bool
    actions: list[str]
    explanation: str
    answers: Facts
