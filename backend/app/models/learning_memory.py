"""SQLAlchemy ORM model for learning_memory."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class LearningMemory(TimestampMixin, Base):
    """Per-user adaptive learning memory used by Socratic AI guidance."""

    __tablename__ = "learning_memory"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    weak_patterns: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    strong_patterns: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    hint_dependency_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        server_default="0",
        nullable=False,
    )
    interview_readiness: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        server_default="0",
        nullable=False,
    )
    socratic_depth_preference: Mapped[str] = mapped_column(
        String(32),
        default="balanced",
        server_default="balanced",
        nullable=False,
    )
    recent_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_session_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="learning_memory", lazy="raise")
