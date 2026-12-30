"""SQLAlchemy ORM model for achievements (global catalog)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user_achievement import UserAchievement


class Achievement(TimestampMixin, Base):
    """Global achievement definition with criteria and optional title reward."""

    __tablename__ = "achievements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    icon: Mapped[str] = mapped_column(String(32), nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    coin_reward: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    title_reward: Mapped[str | None] = mapped_column(String(200), nullable=True)
    criteria_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False
    )

    user_achievements: Mapped[list[UserAchievement]] = relationship(
        back_populates="achievement",
        lazy="raise",
        passive_deletes=True,
    )
