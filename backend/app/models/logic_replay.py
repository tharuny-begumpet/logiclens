"""SQLAlchemy ORM model for logic_replays."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ProgrammingLanguage, ReplayStatus

if TYPE_CHECKING:
    from app.models.logic_journal import LogicJournal
    from app.models.problem import Problem
    from app.models.user import User


class LogicReplay(TimestampMixin, Base):
    """Step-by-step replay of a student's reasoning and 3-stage progression."""

    __tablename__ = "logic_replays"
    __table_args__ = (
        CheckConstraint(
            "stage_reached >= 1 AND stage_reached <= 3",
            name="stage_reached_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    problem_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("problems.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[ProgrammingLanguage] = mapped_column(
        SAEnum(
            ProgrammingLanguage,
            name="replay_language",
            native_enum=False,
            length=16,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=ProgrammingLanguage.PYTHON,
        server_default=ProgrammingLanguage.PYTHON.value,
        nullable=False,
    )
    stage_reached: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default="1",
        nullable=False,
    )
    selected_pattern: Mapped[str | None] = mapped_column(String(100), nullable=True)
    thinking_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    algorithm_steps: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    events: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    insight_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    hints_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[ReplayStatus] = mapped_column(
        SAEnum(
            ReplayStatus,
            name="replay_status",
            native_enum=False,
            length=20,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=ReplayStatus.IN_PROGRESS,
        server_default=ReplayStatus.IN_PROGRESS.value,
        index=True,
        nullable=False,
    )

    user: Mapped[User] = relationship(back_populates="logic_replays", lazy="raise")
    problem: Mapped[Problem] = relationship(back_populates="logic_replays", lazy="raise")
    logic_journals: Mapped[list[LogicJournal]] = relationship(
        back_populates="replay",
        lazy="raise",
    )
