"""SQLAlchemy ORM model for workspace_sessions (3-stage workspace persistence)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ProgrammingLanguage, WorkspacePersona, WorkspaceStatus

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User


class WorkspaceSession(TimestampMixin, Base):
    """Per-user 3-stage workspace session for a library problem."""

    __tablename__ = "workspace_sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "problem_id"),
        CheckConstraint(
            "current_stage >= 1 AND current_stage <= 4",
            name="current_stage_range",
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
    current_stage: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default="1",
        nullable=False,
    )
    understand_passed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
    )
    understand_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    hints_used_json: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    stage1_unlocked_explain: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
    )
    stage2_unlocked: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
    )
    stage3_unlocked: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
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
        default=WorkspacePersona.SOCRATIC,
        server_default=WorkspacePersona.SOCRATIC.value,
        nullable=False,
    )
    pattern_choice: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_structure_choice: Mapped[str | None] = mapped_column(String(100), nullable=True)
    approach_choice: Mapped[str | None] = mapped_column(String(200), nullable=True)
    explanation_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation_score_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    algorithm_steps_json: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    pseudocode: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_complexity: Mapped[str | None] = mapped_column(String(64), nullable=True)
    space_complexity: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hints_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    language: Mapped[ProgrammingLanguage] = mapped_column(
        SAEnum(
            ProgrammingLanguage,
            name="programming_language",
            native_enum=False,
            length=16,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=ProgrammingLanguage.PYTHON,
        server_default=ProgrammingLanguage.PYTHON.value,
        nullable=False,
    )
    last_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluation_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    status: Mapped[WorkspaceStatus] = mapped_column(
        SAEnum(
            WorkspaceStatus,
            name="workspace_status",
            native_enum=False,
            length=20,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=WorkspaceStatus.IN_PROGRESS,
        server_default=WorkspaceStatus.IN_PROGRESS.value,
        index=True,
        nullable=False,
    )

    user: Mapped[User] = relationship(back_populates="workspace_sessions", lazy="raise")
    problem: Mapped[Problem] = relationship(back_populates="workspace_sessions", lazy="raise")
