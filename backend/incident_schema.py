"""Only these choices can enter session memory. No free-form incident text."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

Category = Literal["unknown", "phishing", "bank_kyc", "upi_payment", "fake_support",
                   "job", "investment", "impersonation", "digital_arrest", "link", "account"]
Intent = Literal["assess", "protect", "report", "unclear"]


class Update(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    category: Category | None = None
    intent: Intent | None = None
    channel: Literal["sms", "email", "call", "chat", "website", "other"] | None = None
    requested: Literal["payment", "credentials", "click", "install", "other"] | None = None
    clicked: bool | None = None
    shared: bool | None = None
    lost_money: bool | None = None
    ongoing: bool | None = None

    @model_validator(mode="after")
    def require_facts(self):
        if not self.model_fields_set or any(getattr(self, k) is None for k in self.model_fields_set):
            raise ValueError("Provide known facts only")
        return self


class Incident(BaseModel):
    category: Category = "unknown"
    intent: Intent = "unclear"
    channel: str | None = None
    requested: str | None = None
    clicked: bool | None = None
    shared: bool | None = None
    lost_money: bool | None = None
    ongoing: bool | None = None

    def missing(self):
        if self.lost_money or self.intent == "report":
            return []
        fields = []
        if self.category in {"digital_arrest", "fake_support", "impersonation"}:
            fields.append("ongoing")
        if self.requested == "payment" or self.category in {"upi_payment", "investment", "job"}:
            fields.append("lost_money")
        if self.category in {"link", "phishing", "bank_kyc"} or self.requested == "click":
            fields.append("clicked")
        if self.clicked or self.requested == "credentials" or self.category in {"account", "fake_support"}:
            fields.append("shared")
        if self.shared:
            fields.append("lost_money")
        if self.clicked is not False and self.category not in {"account", "link"}:
            fields.extend(["requested", "channel"])
        return list(dict.fromkeys(k for k in fields if getattr(self, k) is None))
