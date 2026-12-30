"""SQLAlchemy ORM model for logic_cards."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User


class LogicCard(TimestampMixin, Base):
    """Spaced-repetition conceptual flashcard (Socratic prompt and pattern insight)."""

    __tablename__ = "logic_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    problem_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("problems.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    pattern_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    front_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    back_insight: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    mastery_level: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    ease_factor: Mapped[float] = mapped_column(
        Float,
        default=2.5,
        server_default="2.5",
        nullable=False,
    )
    interval_days: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
        nullable=False,
    )
    next_review_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=True,
    )
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="logic_cards", lazy="raise")
    problem: Mapped[Problem | None] = relationship(back_populates="logic_cards", lazy="raise")
