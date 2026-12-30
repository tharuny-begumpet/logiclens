"""Pydantic v2 schemas for Weekly AI Progress Reports."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

SourceValue = Literal["gemini", "openai", "fallback"]


class WeeklyReportResponse(BaseModel):
    id: int
    week_start: date
    week_end: date
    problems_solved: int = Field(ge=0)
    replays_count: int = Field(ge=0)
    journals_count: int = Field(ge=0)
    logic_score_delta: float
    confidence_delta: float
    most_improved_topic: str | None = None
    focus_areas: list[str]
    ai_summary: str
    source: SourceValue
    created_at: datetime


class WeeklyReportListResponse(BaseModel):
    items: list[WeeklyReportResponse]
    has_data: bool
