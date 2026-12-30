"""SQLAlchemy ORM model for users."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, Enum as SAEnum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import AIPersona, ProgrammingLanguage, UserRole

if TYPE_CHECKING:
    from app.models.daily_logic_progress import DailyLogicProgress
    from app.models.escape_room_session import EscapeRoomSession
    from app.models.learning_memory import LearningMemory
    from app.models.logic_card import LogicCard
    from app.models.logic_dna import LogicDNA
    from app.models.logic_journal import LogicJournal
    from app.models.logic_replay import LogicReplay
    from app.models.password_reset_token import PasswordResetToken
    from app.models.problem import Problem
    from app.models.refresh_token import RefreshToken
    from app.models.user_problem_status import UserProblemStatus
    from app.models.user_logic_card import UserLogicCard
    from app.models.workspace_session import WorkspaceSession
    from app.models.mock_interview_session import MockInterviewSession
    from app.models.user_achievement import UserAchievement
    from app.models.user_code_item import UserCodeItem
    from app.models.weekly_progress_report import WeeklyProgressReport
    from app.models.world_unlock import WorldUnlock


class User(TimestampMixin, Base):
    """Registered LogicLens user account with RBAC role and profile preferences."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(
            UserRole,
            name="user_role",
            native_enum=False,
            length=16,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=UserRole.STUDENT,
        server_default=UserRole.STUDENT.value,
        index=True,
        nullable=False,
    )
    preferred_language: Mapped[ProgrammingLanguage] = mapped_column(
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
    ai_persona_default: Mapped[AIPersona] = mapped_column(
        SAEnum(
            AIPersona,
            name="ai_persona",
            native_enum=False,
            length=32,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=AIPersona.SOCRATIC_GUIDE,
        server_default=AIPersona.SOCRATIC_GUIDE.value,
        nullable=False,
    )
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    active_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    xp: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    coins: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    current_streak: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    longest_streak: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    last_active_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="1",
        nullable=False,
    )

    learning_memory: Mapped[LearningMemory | None] = relationship(
        back_populates="user",
        uselist=False,
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    logic_dna: Mapped[LogicDNA | None] = relationship(
        back_populates="user",
        uselist=False,
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    password_reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    authored_problems: Mapped[list[Problem]] = relationship(
        back_populates="author",
        lazy="raise",
    )
    logic_replays: Mapped[list[LogicReplay]] = relationship(
        back_populates="user",
        lazy="raise",
        passive_deletes=True,
    )
    logic_journals: Mapped[list[LogicJournal]] = relationship(
        back_populates="user",
        lazy="raise",
        passive_deletes=True,
    )
    logic_cards: Mapped[list[LogicCard]] = relationship(
        back_populates="user",
        lazy="raise",
        passive_deletes=True,
    )
    escape_room_sessions: Mapped[list[EscapeRoomSession]] = relationship(
        back_populates="user",
        lazy="raise",
        passive_deletes=True,
    )
    daily_progress: Mapped[list[DailyLogicProgress]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    user_problem_statuses: Mapped[list[UserProblemStatus]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    workspace_sessions: Mapped[list[WorkspaceSession]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    logic_card_unlocks: Mapped[list[UserLogicCard]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    mock_interviews: Mapped[list[MockInterviewSession]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    weekly_reports: Mapped[list[WeeklyProgressReport]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    world_unlocks: Mapped[list[WorldUnlock]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    user_achievements: Mapped[list[UserAchievement]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    code_items: Mapped[list[UserCodeItem]] = relationship(
        back_populates="user",
        lazy="raise",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
