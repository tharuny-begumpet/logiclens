"""Pydantic v2 schemas for Logic Replay, Logic Journal, and collectible Logic Cards."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SourceValue = Literal["gemini", "openai", "fallback"]
ReplayStatusValue = Literal["in_progress", "completed", "abandoned"]
CardUnlockReason = Literal["solved_problem", "pattern_mastery"]


class ReplayGenerateRequest(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class ReplayTimelineStep(BaseModel):
    order: int = Field(ge=1)
    title: str
    detail: str


class ReplaySummaryItem(BaseModel):
    id: int
    problem_id: int
    problem_title: str
    problem_pattern: str
    problem_difficulty: str
    pattern: str | None = None
    status: ReplayStatusValue
    hints_used: int = Field(ge=0)
    duration_seconds: int | None = None
    created_at: datetime


class ReplayListResponse(BaseModel):
    items: list[ReplaySummaryItem]
    has_data: bool


class ReplayInsight(BaseModel):
    message: str
    focus_pattern: str
    source: SourceValue


class ReplayDetailResponse(BaseModel):
    summary: ReplaySummaryItem
    steps: list[ReplayTimelineStep]
    insight: ReplayInsight


class JournalCreateRequest(BaseModel):
    problem_id: int
    what_clicked: str = Field(min_length=10, max_length=6000)
    mistakes_made: str | None = Field(default=None, max_length=4000)
    key_takeaway: str | None = Field(default=None, max_length=2000)
    confidence_rating: int | None = Field(default=None, ge=1, le=5)


class JournalUpdateRequest(BaseModel):
    what_clicked: str | None = Field(default=None, min_length=10, max_length=6000)
    mistakes_made: str | None = Field(default=None, max_length=4000)
    key_takeaway: str | None = Field(default=None, max_length=2000)
    confidence_rating: int | None = Field(default=None, ge=1, le=5)


class JournalAISummary(BaseModel):
    key_insight: str
    common_pitfall: str
    review_tip: str
    source: SourceValue


class JournalEntryItem(BaseModel):
    id: int
    problem_id: int | None = None
    problem_title: str | None = None
    pattern_category: str | None = None
    topic: str | None = None
    title: str
    what_clicked: str
    mistakes_made: str | None = None
    key_takeaway: str | None = None
    ai_summary: JournalAISummary
    confidence_rating: int | None = None
    created_at: datetime
    updated_at: datetime


class JournalListResponse(BaseModel):
    items: list[JournalEntryItem]
    has_data: bool


class LogicCardSummary(BaseModel):
    id: int
    pattern: str
    title: str
    unlocked: bool
    solved_count: int = Field(ge=0)
    mastery_percent: float = Field(ge=0, le=100)
    unlock_reason: CardUnlockReason | None = None


class LogicCardListResponse(BaseModel):
    items: list[LogicCardSummary]
    unlocked_count: int = Field(ge=0)


class LogicCardDetailResponse(BaseModel):
    id: int
    pattern: str
    title: str
    unlocked: bool
    solved_count: int = Field(ge=0)
    mastery_percent: float = Field(ge=0, le=100)
    unlock_reason: CardUnlockReason | None = None
    when_to_use: str | None = None
    time_complexity: str | None = None
    space_complexity: str | None = None
    common_mistakes: list[str] = []
    interview_questions: list[str] = []
