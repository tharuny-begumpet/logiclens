"""SQLAlchemy ORM model for logic_journals."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, ForeignKey, Integer, JSON, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.logic_replay import LogicReplay
    from app.models.problem import Problem
    from app.models.user import User


class LogicJournal(TimestampMixin, Base):
    """Reflective journal entry capturing insights and mistakes after solving."""

    __tablename__ = "logic_journals"
    __table_args__ = (
        CheckConstraint(
            "confidence_rating IS NULL OR (confidence_rating >= 1 AND confidence_rating <= 5)",
            name="confidence_rating_range",
        ),
    )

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
    replay_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("logic_replays.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    entry_text: Mapped[str] = mapped_column(Text, nullable=False)
    key_takeaways: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    mistakes_noted: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    pattern_tags: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    confidence_rating: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    ai_summary_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    user: Mapped[User] = relationship(back_populates="logic_journals", lazy="raise")
    problem: Mapped[Problem | None] = relationship(back_populates="logic_journals", lazy="raise")
    replay: Mapped[LogicReplay | None] = relationship(back_populates="logic_journals", lazy="raise")
