"""SQLAlchemy ORM model for user_logic_cards (per-user card unlock join)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.logic_card_definition import LogicCardDefinition
    from app.models.user import User


class UserLogicCard(TimestampMixin, Base):
    """Records that a user unlocked a collectible Logic Card for a pattern."""

    __tablename__ = "user_logic_cards"
    __table_args__ = (
        UniqueConstraint("user_id", "card_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    card_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("logic_card_definitions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    unlocked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    unlock_reason: Mapped[str] = mapped_column(String(200), nullable=False)

    user: Mapped[User] = relationship(back_populates="logic_card_unlocks", lazy="raise")
    card_definition: Mapped[LogicCardDefinition] = relationship(
        back_populates="user_logic_cards",
        lazy="raise",
    )
