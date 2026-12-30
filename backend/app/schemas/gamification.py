"""Pydantic v2 schemas for Gamification, Leaderboard, and Achievements."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TimeframeValue = Literal["all_time", "weekly"]


class LeaderboardEntry(BaseModel):
    rank: int = Field(ge=1)
    user_id: int
    display_name: str
    active_title: str | None = None
    xp: int = Field(ge=0)
    current_streak: int = Field(ge=0)
    problems_solved: int = Field(ge=0)
    worlds_escaped: int = Field(ge=0)


class LeaderboardResponse(BaseModel):
    items: list[LeaderboardEntry]
    timeframe: TimeframeValue
    total: int = Field(ge=0)
    own_rank: LeaderboardEntry | None = None


class AchievementItem(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    category: str
    icon: str
    xp_reward: int = Field(ge=0)
    coin_reward: int = Field(ge=0)
    title_reward: str | None = None
    unlocked: bool
    unlocked_at: datetime | None = None
    progress_hint: str


class AchievementListResponse(BaseModel):
    items: list[AchievementItem]
    unlocked_count: int = Field(ge=0)


class EquipTitleRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class EquipTitleResponse(BaseModel):
    active_title: str
