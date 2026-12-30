"""SQLAlchemy ORM model for world_unlocks (per-user world unlock join)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.world import World


class WorldUnlock(TimestampMixin, Base):
    """Records that a user has unlocked a themed world."""

    __tablename__ = "world_unlocks"
    __table_args__ = (
        UniqueConstraint("user_id", "world_id"),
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
    unlocked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    user: Mapped[User] = relationship(back_populates="world_unlocks", lazy="raise")
    world: Mapped[World] = relationship(back_populates="user_world_unlocks", lazy="raise")
