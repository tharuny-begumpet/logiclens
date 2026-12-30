"""SQLAlchemy ORM model for logic_card_definitions (global collectible card catalog)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user_logic_card import UserLogicCard


class LogicCardDefinition(TimestampMixin, Base):
    """Global collectible Logic Card describing one core algorithmic pattern."""

    __tablename__ = "logic_card_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pattern_category: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    when_to_use: Mapped[str] = mapped_column(Text, nullable=False)
    time_complexity: Mapped[str] = mapped_column(String(64), nullable=False)
    space_complexity: Mapped[str] = mapped_column(String(64), nullable=False)
    common_mistakes: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    interview_questions: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="1",
        nullable=False,
    )

    user_logic_cards: Mapped[list[UserLogicCard]] = relationship(
        back_populates="card_definition",
        lazy="raise",
        passive_deletes=True,
    )
