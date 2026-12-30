"""SQLAlchemy ORM model for escape_room_sessions."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    SmallInteger,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import EscapeRoomStatus

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User
    from app.models.world import World


class EscapeRoomSession(TimestampMixin, Base):
    """Timed escape room session tied to a LogicLens world and optional problem."""

    __tablename__ = "escape_room_sessions"
    __table_args__ = (
        CheckConstraint(
            "current_stage >= 1 AND current_stage <= 5",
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
    world_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("worlds.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    problem_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("problems.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    status: Mapped[EscapeRoomStatus] = mapped_column(
        SAEnum(
            EscapeRoomStatus,
            name="escape_room_status",
            native_enum=False,
            length=20,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=EscapeRoomStatus.ACTIVE,
        server_default=EscapeRoomStatus.ACTIVE.value,
        index=True,
        nullable=False,
    )
    current_stage: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default="1",
        nullable=False,
    )
    time_limit_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    time_remaining_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    hints_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )
    clues_unlocked: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    current_room: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        server_default="1",
        nullable=False,
    )
    rooms_state_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    hints_remaining: Mapped[int] = mapped_column(
        SmallInteger,
        default=3,
        server_default="3",
        nullable=False,
    )
    hints_used_json: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    rewards_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="escape_room_sessions", lazy="raise")
    world: Mapped[World] = relationship(back_populates="escape_room_sessions", lazy="raise")
    problem: Mapped[Problem | None] = relationship(
        back_populates="escape_room_sessions",
        lazy="raise",
    )
