"""SQLAlchemy ORM model for worlds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.escape_room_session import EscapeRoomSession
    from app.models.problem import Problem
    from app.models.world_unlock import WorldUnlock


class World(TimestampMixin, Base):
    """Themed problem-solving world used for progression and escape room sessions."""

    __tablename__ = "worlds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    theme: Mapped[str] = mapped_column(String(64), nullable=False)
    difficulty_tier: Mapped[str] = mapped_column(String(32), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    unlock_criteria: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    rooms_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(32), nullable=True)
    color_theme: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="1",
        nullable=False,
    )

    problems: Mapped[list[Problem]] = relationship(back_populates="world", lazy="raise")
    escape_room_sessions: Mapped[list[EscapeRoomSession]] = relationship(
        back_populates="world",
        lazy="raise",
        passive_deletes=True,
    )
    user_world_unlocks: Mapped[list[WorldUnlock]] = relationship(
        back_populates="world",
        lazy="raise",
        passive_deletes=True,
    )
