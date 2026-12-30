"""SQLAlchemy ORM model for user_problem_status (per-user problem progression)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ProblemStatus

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User


class UserProblemStatus(TimestampMixin, Base):
    """Per-user status and attempt tracking for a library problem."""

    __tablename__ = "user_problem_status"
    __table_args__ = (
        UniqueConstraint("user_id", "problem_id"),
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
    status: Mapped[ProblemStatus] = mapped_column(
        SAEnum(
            ProblemStatus,
            name="problem_status",
            native_enum=False,
            length=16,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=ProblemStatus.UNSOLVED,
        server_default=ProblemStatus.UNSOLVED.value,
        index=True,
        nullable=False,
    )
    attempts_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    last_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="user_problem_statuses", lazy="raise")
    problem: Mapped[Problem] = relationship(back_populates="user_problem_statuses", lazy="raise")
