"""SQLAlchemy ORM model for problems."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Enum as SAEnum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ProblemDifficulty

if TYPE_CHECKING:
    from app.models.escape_room_session import EscapeRoomSession
    from app.models.logic_card import LogicCard
    from app.models.logic_journal import LogicJournal
    from app.models.logic_replay import LogicReplay
    from app.models.user import User
    from app.models.user_code_item import UserCodeItem
    from app.models.user_problem_status import UserProblemStatus
    from app.models.workspace_session import WorkspaceSession
    from app.models.mock_interview_session import MockInterviewSession
    from app.models.world import World


class Problem(TimestampMixin, Base):
    """Coding/algorithmic problem used across the 3-stage workspace."""

    __tablename__ = "problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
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
    pattern_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    topic: Mapped[str] = mapped_column(
        String(100),
        index=True,
        nullable=False,
        server_default="",
    )
    languages: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    constraints: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    examples: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    starter_templates: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    solution_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    is_custom: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        index=True,
        nullable=False,
    )
    test_cases: Mapped[list[Any] | None] = mapped_column(JSON, nullable=True)
    expected_complexity: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    world_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("worlds.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    created_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        index=True,
        nullable=False,
    )

    world: Mapped[World | None] = relationship(back_populates="problems", lazy="raise")
    author: Mapped[User | None] = relationship(back_populates="authored_problems", lazy="raise")
    logic_replays: Mapped[list[LogicReplay]] = relationship(
        back_populates="problem",
        lazy="raise",
        passive_deletes=True,
    )
    logic_journals: Mapped[list[LogicJournal]] = relationship(
        back_populates="problem",
        lazy="raise",
    )
    logic_cards: Mapped[list[LogicCard]] = relationship(
        back_populates="problem",
        lazy="raise",
    )
    escape_room_sessions: Mapped[list[EscapeRoomSession]] = relationship(
        back_populates="problem",
        lazy="raise",
    )
    user_problem_statuses: Mapped[list[UserProblemStatus]] = relationship(
        back_populates="problem",
        lazy="raise",
        passive_deletes=True,
    )
    code_items: Mapped[list[UserCodeItem]] = relationship(
        back_populates="problem",
        lazy="raise",
        passive_deletes=True,
    )
    workspace_sessions: Mapped[list[WorkspaceSession]] = relationship(
        back_populates="problem",
        lazy="raise",
        passive_deletes=True,
    )
    mock_interviews: Mapped[list[MockInterviewSession]] = relationship(
        back_populates="problem",
        lazy="raise",
        passive_deletes=True,
    )
