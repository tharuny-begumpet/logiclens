"""SQLAlchemy ORM model for weekly_progress_reports."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class WeeklyProgressReport(TimestampMixin, Base):
    """AI-generated 7-day progress narrative aggregating solved, DNA, and journal activity."""

    __tablename__ = "weekly_progress_reports"
    __table_args__ = (
        UniqueConstraint("user_id", "week_start"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    week_start: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    problems_solved: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    replays_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    journals_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    logic_score_delta: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    confidence_delta: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    most_improved_topic: Mapped[str | None] = mapped_column(String(100), nullable=True)
    focus_areas_json: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(
        String(32), default="fallback", server_default="fallback", nullable=False
    )

    user: Mapped[User] = relationship(back_populates="weekly_reports", lazy="raise")
