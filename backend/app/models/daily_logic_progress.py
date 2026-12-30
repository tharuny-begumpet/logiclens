"""SQLAlchemy ORM model for daily_logic_progress time-series analytics."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class DailyLogicProgress(TimestampMixin, Base):
    """Per-user daily snapshot powering progress and analytics charts."""

    __tablename__ = "daily_logic_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "progress_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    progress_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    logic_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    confidence_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    thinking_speed_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    hint_dependency_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    interview_readiness: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    xp_earned: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    coins_earned: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    problems_attempted: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    problems_completed: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )

    user: Mapped[User] = relationship(back_populates="daily_progress", lazy="raise")
