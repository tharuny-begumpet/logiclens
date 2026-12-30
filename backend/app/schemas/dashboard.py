"""Pydantic v2 schemas for dashboard, Logic DNA, pattern mastery, and progress analytics."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

PatternStatus = Literal["strong", "developing", "focus"]
ProgressRange = Literal["7d", "30d", "90d"]
InsightSource = Literal["gemini", "openai", "fallback"]


class DailyChallengeCard(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    pattern_category: str


class RecentActivityItem(BaseModel):
    id: str
    activity_type: Literal["replay", "journal"]
    title: str
    subtitle: str
    pattern_category: str | None = None
    status: str | None = None
    timestamp: datetime


class DailyAIInsight(BaseModel):
    message: str
    focus_pattern: str
    socratic_question: str
    source: InsightSource
    persona: str
    generated_at: datetime


class DashboardSummaryResponse(BaseModel):
    logic_score: float = Field(ge=0, le=100)
    xp: int = Field(ge=0)
    coins: int = Field(ge=0)
    current_streak: int = Field(ge=0)
    longest_streak: int = Field(ge=0)
    interview_readiness: float = Field(ge=0, le=100)
    daily_challenge: DailyChallengeCard | None = None
    strong_topics: list[str]
    weak_topics: list[str]
    recent_activity: list[RecentActivityItem]
    daily_ai_insight: DailyAIInsight
    is_new_user: bool


class LogicDnaTrait(BaseModel):
    key: str
    label: str
    score: float = Field(ge=0, le=100)


class PatternStrengthItem(BaseModel):
    pattern: str
    mastery_percent: float = Field(ge=0, le=100)
    status: PatternStatus


class LogicDnaResponse(BaseModel):
    dominant_archetype: str
    coaching_message: str
    next_milestone: str
    traits: list[LogicDnaTrait]
    pattern_profile: list[PatternStrengthItem]
    has_data: bool


class PatternMasteryResponse(BaseModel):
    patterns: list[PatternStrengthItem]
    average_mastery: float = Field(ge=0, le=100)
    strongest_pattern: str | None = None
    focus_pattern: str | None = None
    total_patterns: int = 12
    has_data: bool


class ProgressPoint(BaseModel):
    date: date
    logic_score: float = Field(ge=0, le=100)
    confidence_score: float = Field(ge=0, le=100)
    thinking_speed_score: float = Field(ge=0, le=100)
    hint_dependency_score: float = Field(ge=0, le=100)
    interview_readiness: float = Field(ge=0, le=100)
    xp_earned: int = Field(ge=0)
    coins_earned: int = Field(ge=0)
    problems_attempted: int = Field(ge=0)
    problems_completed: int = Field(ge=0)


class ProgressDeltas(BaseModel):
    logic_score: float = 0.0
    confidence_score: float = 0.0
    thinking_speed_score: float = 0.0
    hint_dependency_score: float = 0.0
    interview_readiness: float = 0.0


class DashboardProgressResponse(BaseModel):
    range: ProgressRange
    start_date: date
    end_date: date
    has_data: bool
    series: list[ProgressPoint]
    deltas: ProgressDeltas
