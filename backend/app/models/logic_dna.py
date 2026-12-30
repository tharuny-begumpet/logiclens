"""SQLAlchemy ORM model for logic_dna."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class LogicDNA(TimestampMixin, Base):
    """Per-user cognitive and problem-solving profile vector."""

    __tablename__ = "logic_dna"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    pattern_recognition_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    decomposition_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    edge_case_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    complexity_intuition_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    debugging_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    consistency_score: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    skill_vector: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    dominant_archetype: Mapped[str | None] = mapped_column(String(64), nullable=True)

    user: Mapped[User] = relationship(back_populates="logic_dna", lazy="raise")
