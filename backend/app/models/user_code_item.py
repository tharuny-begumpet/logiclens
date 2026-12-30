"""SQLAlchemy ORM model for user_code_items (bookmarks and saved solutions)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.problem import Problem
    from app.models.user import User


class UserCodeItem(TimestampMixin, Base):
    """A learner-saved bookmark or solution snapshot for a problem."""

    __tablename__ = "user_code_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    problem_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("problems.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    language: Mapped[str] = mapped_column(
        String(16),
        default="python",
        server_default="python",
        nullable=False,
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    tags: Mapped[list[Any]] = mapped_column(JSON, default=list, nullable=False)

    user: Mapped[User] = relationship(back_populates="code_items", lazy="raise")
    problem: Mapped[Problem | None] = relationship(back_populates="code_items", lazy="raise")
