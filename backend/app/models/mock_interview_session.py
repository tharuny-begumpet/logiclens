"""SQLAlchemy ORM model for mock_interview_sessions."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import MockInterviewStatus, ProblemDifficulty, WorkspacePersona

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User


class MockInterviewSession(TimestampMixin, Base):
    """Timed AI mock interview session with multi-turn transcript and scorecard."""

    __tablename__ = "mock_interview_sessions"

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
    persona: Mapped[WorkspacePersona] = mapped_column(
        SAEnum(
            WorkspacePersona,
            name="workspace_persona",
            native_enum=False,
            length=32,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=WorkspacePersona.INTERVIEWER,
        server_default=WorkspacePersona.INTERVIEWER.value,
        nullable=False,
    )
    difficulty: Mapped[ProblemDifficulty] = mapped_column(
        SAEnum(
            ProblemDifficulty,
            name="problem_difficulty",
            native_enum=False,
            length=16,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        index=True,
        nullable=False,
    )
    status: Mapped[MockInterviewStatus] = mapped_column(
        SAEnum(
            MockInterviewStatus,
            name="mock_interview_status",
            native_enum=False,
            length=20,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=MockInterviewStatus.IN_PROGRESS,
        server_default=MockInterviewStatus.IN_PROGRESS.value,
        index=True,
        nullable=False,
    )
    transcript_json: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    scores_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    readiness_delta: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        server_default="0",
        nullable=False,
    )
    feedback_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="mock_interviews", lazy="raise")
    problem: Mapped[Problem] = relationship(back_populates="mock_interviews", lazy="raise")
