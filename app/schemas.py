from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class SessionCreateIn(BaseModel):
    language: Literal["en", "hi"] = "en"


class TextTurnIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class TriagePayload(BaseModel):
    intent: str
    urgency_level: Literal["LOW", "MODERATE", "URGENT"]
    symptoms: list[str]
    duration_text: Optional[str] = None
    clarification_needed: bool = False


class TurnResponse(BaseModel):
    session_id: str
    stage: str
    completed: bool
    transcript: str
    assistant_prompt: str
    triage: TriagePayload
