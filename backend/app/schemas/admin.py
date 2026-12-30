"""Pydantic v2 schemas for the Admin Panel."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ProblemDifficulty, UserRole


class PlatformOverview(BaseModel):
    total_users: int = Field(ge=0)
    students: int = Field(ge=0)
    mentors: int = Field(ge=0)
    admins: int = Field(ge=0)
    total_problems: int = Field(ge=0)
    total_replays: int = Field(ge=0)
    total_interviews: int = Field(ge=0)
    total_escapes: int = Field(ge=0)
    active_users_this_week: int = Field(ge=0)


class UserAdminItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    username: str
    full_name: str
    role: str
    xp: int
    is_active: bool
    created_at: datetime


class UserListResponse(BaseModel):
    items: list[UserAdminItem]


class RoleUpdateRequest(BaseModel):
    role: UserRole


class ProblemCreateRequest(BaseModel):
    slug: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=200)
    difficulty: ProblemDifficulty
    pattern_category: str = Field(min_length=1, max_length=100)
    topic: str = Field(min_length=1, max_length=100)
    languages: list[str] = Field(min_length=1)
    description: str = Field(min_length=1)
    constraints: list[str] = []
    examples: list[dict[str, Any]] = []
    starter_templates: dict[str, str] = {}
    test_cases: list[dict[str, str]] = []
    is_published: bool = False


class ProblemUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    difficulty: ProblemDifficulty | None = None
    pattern_category: str | None = Field(default=None, min_length=1, max_length=100)
    topic: str | None = Field(default=None, min_length=1, max_length=100)
    languages: list[str] | None = None
    description: str | None = None
    constraints: list[str] | None = None
    examples: list[dict[str, Any]] | None = None
    starter_templates: dict[str, str] | None = None
    test_cases: list[dict[str, str]] | None = None
    is_published: bool | None = None


class AchievementCreateRequest(BaseModel):
    slug: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1, max_length=64)
    icon: str = Field(min_length=1, max_length=32)
    xp_reward: int = Field(default=0, ge=0)
    coin_reward: int = Field(default=0, ge=0)
    title_reward: str | None = Field(default=None, max_length=200)
    criteria_json: dict[str, Any]
    is_active: bool = True


class AchievementUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=64)
    icon: str | None = Field(default=None, min_length=1, max_length=32)
    xp_reward: int | None = Field(default=None, ge=0)
    coin_reward: int | None = Field(default=None, ge=0)
    title_reward: str | None = Field(default=None, max_length=200)
    criteria_json: dict[str, Any] | None = None
    is_active: bool | None = None
