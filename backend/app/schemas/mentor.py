"""Pydantic v2 schemas for the Mentor Panel."""

from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, Field


class StudentSummary(BaseModel):
    id: int
    full_name: str
    email: str
    xp: int = Field(ge=0)
    current_streak: int = Field(ge=0)
    problems_solved: int = Field(ge=0)
    weak_patterns: list[str]
    interview_readiness: float = Field(ge=0, le=100)
    last_active_date: date | None = None


class StudentListResponse(BaseModel):
    items: list[StudentSummary]
    has_data: bool


class ReplaySummaryMini(BaseModel):
    id: int
    problem_title: str
    pattern: str | None
    status: str
    hints_used: int
    created_at: datetime


class JournalSummaryMini(BaseModel):
    id: int
    title: str
    pattern_category: str | None
    confidence_rating: int | None
    created_at: datetime


class InterviewSummaryMini(BaseModel):
    id: int
    problem_title: str
    persona: str
    status: str
    overall_score: float | None
    started_at: datetime


class DnaTrait(BaseModel):
    key: str
    label: str
    score: float


class StudentDetailResponse(BaseModel):
    summary: StudentSummary
    logic_dna_traits: list[DnaTrait]
    recent_replays: list[ReplaySummaryMini]
    recent_journals: list[JournalSummaryMini]
    recent_interviews: list[InterviewSummaryMini]
