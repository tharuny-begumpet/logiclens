"""Pydantic v2 schemas for problem library, roadmap, recommendations, and revision."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ProblemStatusValue = Literal["unsolved", "in_progress", "solved"]
ProblemDifficultyValue = Literal["beginner", "easy", "medium", "hard"]
RecommendationSource = Literal["gemini", "openai", "fallback"]
RoadmapNodeState = Literal["locked", "unlocked", "completed"]
RevisionReasonKey = Literal[
    "high_hint_usage",
    "incorrect_attempts",
    "slow_thinking",
    "weak_topic",
]


class ProblemListItem(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: ProblemDifficultyValue
    pattern_category: str
    topic: str
    languages: list[str]
    tags: list[str] = []
    is_custom: bool = False
    status: ProblemStatusValue


class PaginatedProblemsResponse(BaseModel):
    items: list[ProblemListItem]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=50)
    total_pages: int = Field(ge=0)
    has_data: bool


class AttemptSummary(BaseModel):
    attempts_count: int = Field(ge=0)
    hints_used_total: int = Field(ge=0)
    best_stage_reached: int | None = Field(default=None, ge=1, le=3)
    last_attempt_at: datetime | None = None


class ProblemDetailResponse(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: ProblemDifficultyValue
    pattern_category: str
    topic: str
    languages: list[str]
    description: str
    constraints: list[str]
    examples: list[dict[str, str]]
    tags: list[str] = []
    is_custom: bool = False
    has_solution: bool = False
    status: ProblemStatusValue
    attempt_summary: AttemptSummary


class RoadmapProblemItem(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: ProblemDifficultyValue
    pattern_category: str
    topic: str
    status: ProblemStatusValue
    tags: list[str] = []


class RoadmapNode(BaseModel):
    order: int = Field(ge=0)
    topic: str
    state: RoadmapNodeState
    mastery_percent: float = Field(ge=0, le=100)
    problems: list[RoadmapProblemItem]


class RoadmapResponse(BaseModel):
    nodes: list[RoadmapNode]
    completed_count: int = Field(ge=0)
    unlocked_count: int = Field(ge=0)
    current_topic: str | None = None
    has_data: bool


class RecommendedProblemCard(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: ProblemDifficultyValue
    pattern_category: str
    topic: str


class RecommendationResponse(BaseModel):
    next_problem: RecommendedProblemCard | None = None
    next_topic: str
    next_pattern: str
    recommended_difficulty: ProblemDifficultyValue
    mock_interview_prompt: str
    reason: str
    source: RecommendationSource
    generated_at: datetime


class RevisionItem(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: ProblemDifficultyValue
    pattern_category: str
    topic: str
    status: ProblemStatusValue
    reasons: list[RevisionReasonKey]


class RevisionQueueResponse(BaseModel):
    items: list[RevisionItem]
    has_data: bool
