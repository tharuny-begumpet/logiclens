"""Pydantic v2 schemas for AI Mock Interview."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

InterviewPersonaValue = Literal["teacher", "interviewer", "socratic", "game_master"]
InterviewStatusValue = Literal["in_progress", "completed", "abandoned"]
InterviewDifficultyValue = Literal["easy", "medium", "hard"]
SourceValue = Literal["gemini", "openai", "fallback"]


class InterviewStartRequest(BaseModel):
    problem_id: int | None = None
    difficulty: InterviewDifficultyValue | None = None
    persona: InterviewPersonaValue = "interviewer"


class InterviewTurnRequest(BaseModel):
    response: str = Field(min_length=5, max_length=4000)


class TranscriptMessage(BaseModel):
    role: Literal["interviewer", "student"]
    text: str
    at: datetime


class InterviewSessionSummary(BaseModel):
    id: int
    problem_id: int
    problem_title: str
    problem_pattern: str
    problem_difficulty: str
    persona: InterviewPersonaValue
    status: InterviewStatusValue
    started_at: datetime
    completed_at: datetime | None = None
    turns: int = Field(ge=0)
    overall_score: float | None = None


class InterviewScorecard(BaseModel):
    communication: float = Field(ge=0, le=100)
    logic: float = Field(ge=0, le=100)
    algorithm_selection: float = Field(ge=0, le=100)
    data_structures: float = Field(ge=0, le=100)
    optimization: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=100)
    overall: float = Field(ge=0, le=100)
    strengths: list[str]
    improvements: list[str]


class InterviewDetailResponse(BaseModel):
    summary: InterviewSessionSummary
    transcript: list[TranscriptMessage]
    scorecard: InterviewScorecard | None = None
    feedback_summary: str | None = None
    readiness_delta: float = 0.0
    source: SourceValue = "fallback"


class InterviewListResponse(BaseModel):
    items: list[InterviewSessionSummary]
    has_data: bool


class InterviewTurnResponse(BaseModel):
    transcript: list[TranscriptMessage]
    source: SourceValue
