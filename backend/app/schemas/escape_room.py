"""Pydantic v2 schemas for the Logic Escape Room module."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

RoomNumber = Literal[1, 2, 3, 4, 5]
EscapeRoomStatusValue = Literal["active", "escaped", "timed_out", "abandoned"]
SourceValue = Literal["gemini", "openai", "fallback"]
ComplexityValue = Literal["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(n^3)", "O(2^n)"]


class Room1Request(BaseModel):
    pattern: str = Field(min_length=1, max_length=100)
    data_structure: str = Field(min_length=1, max_length=100)


class Room2Request(BaseModel):
    steps: list[str] = Field(min_length=1, max_length=20)


class Room3Request(BaseModel):
    selected_option_index: int = Field(ge=0)


class Room4Request(BaseModel):
    input_desc: str = Field(min_length=5, max_length=1000)
    processing_desc: str = Field(min_length=5, max_length=1000)
    output_desc: str = Field(min_length=5, max_length=1000)
    algorithm_desc: str = Field(min_length=5, max_length=2000)
    time_complexity: ComplexityValue


class Room5SubmitRequest(BaseModel):
    language: str | None = None
    code: str = Field(min_length=1, max_length=50000)


class HintRequest(BaseModel):
    room: RoomNumber


class GuideRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class RoomStatus(BaseModel):
    room: int = Field(ge=1, le=5)
    passed: bool
    unlocked: bool
    answer_snapshot: dict[str, Any] | None = None


class WorldSummary(BaseModel):
    id: int
    slug: str
    title: str
    description: str
    difficulty_tier: str
    theme: str
    icon: str | None = None
    color_theme: str | None = None
    order_index: int
    unlocked: bool
    escaped: bool
    best_time_seconds: int | None = None


class WorldListResponse(BaseModel):
    items: list[WorldSummary]


class SessionProgressResponse(BaseModel):
    session_id: int
    world_id: int
    world_title: str
    world_icon: str | None = None
    world_color: str | None = None
    current_room: int = Field(ge=1, le=5)
    status: EscapeRoomStatusValue
    hints_remaining: int = Field(ge=0)
    rooms: list[RoomStatus]
    started_at: datetime
    rewards: dict[str, Any] | None = None


class RoomResultResponse(BaseModel):
    passed: bool
    feedback: str
    next_room_unlocked: bool
    source: SourceValue


class HintResponse(BaseModel):
    clue: str
    hint_level: int = Field(ge=1, le=3)
    hints_remaining: int = Field(ge=0)
    source: SourceValue


class GuideResponse(BaseModel):
    reply: str
    source: SourceValue


class EscapeVictoryResponse(BaseModel):
    xp_earned: int = Field(ge=0)
    coins_earned: int = Field(ge=0)
    keys_earned: int = Field(ge=0)
    badges: list[str]
    title: str
    newly_unlocked_worlds: list[str]
    execution_status: str
    review_summary: str
    source: SourceValue
