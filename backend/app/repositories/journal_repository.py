"""Repository layer for Logic Journal persistence."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.logic_journal import LogicJournal
from app.models.problem import Problem


class JournalRepository:
    """Data-access layer powering /api/v1/journal endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_problem_by_id(self, problem_id: int) -> Problem | None:
        stmt = select(Problem).where(Problem.id == problem_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_journals(
        self,
        user_id: int,
        *,
        topic: str | None = None,
        pattern: str | None = None,
        search: str | None = None,
        limit: int = 50,
    ) -> list[LogicJournal]:
        conditions = [LogicJournal.user_id == user_id]
        if topic:
            conditions.append(func.lower(Problem.topic) == topic.strip().lower())
        if pattern:
            conditions.append(func.lower(Problem.pattern_category) == pattern.strip().lower())
        if search:
            needle = f"%{search.strip()}%"
            conditions.append(
                or_(
                    LogicJournal.title.ilike(needle),
                    LogicJournal.entry_text.ilike(needle),
                )
            )
        stmt = (
            select(LogicJournal)
            .options(selectinload(LogicJournal.problem))
            .join(Problem, LogicJournal.problem_id == Problem.id, isouter=True)
            .where(*conditions)
            .order_by(LogicJournal.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_journal(self, user_id: int, entry_id: int) -> LogicJournal | None:
        stmt = (
            select(LogicJournal)
            .options(selectinload(LogicJournal.problem))
            .where(LogicJournal.user_id == user_id, LogicJournal.id == entry_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_journal(self, entry: LogicJournal) -> None:
        self.db.add(entry)
