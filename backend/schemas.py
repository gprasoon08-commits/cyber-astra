from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["english", "telugu", "tenglish"]


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    message: str = Field(min_length=1, max_length=2000)
    language: Language


class ChatResponse(BaseModel):
    success: Literal[True] = True
    response: str = Field(min_length=1)
    language: Language


class Status(BaseModel):
    credentials_configured: bool
    model_configured: bool
    connectivity: Literal["unverified"] = "unverified"
