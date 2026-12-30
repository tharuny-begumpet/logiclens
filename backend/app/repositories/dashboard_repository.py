"""Repository layer for dashboard analytics and summary queries (read-only data access)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.daily_logic_progress import DailyLogicProgress
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.problem import Problem


class DashboardRepository:
    """Data-access layer powering LogicLens dashboard endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_learning_memory(self, user_id: int) -> LearningMemory | None:
        stmt = select(LearningMemory).where(LearningMemory.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_logic_dna(self, user_id: int) -> LogicDNA | None:
        stmt = select(LogicDNA).where(LogicDNA.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_published_problems_count(self) -> int:
        stmt = select(func.count(Problem.id)).where(Problem.is_published.is_(True))
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_published_problem_at_offset(self, offset: int) -> Problem | None:
        stmt = (
            select(Problem)
            .where(Problem.is_published.is_(True))
            .order_by(Problem.id.asc())
            .offset(offset)
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_recent_replays(self, user_id: int, limit: int = 6) -> list[LogicReplay]:
        stmt = (
            select(LogicReplay)
            .options(selectinload(LogicReplay.problem))
            .where(LogicReplay.user_id == user_id)
            .order_by(LogicReplay.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_recent_journals(self, user_id: int, limit: int = 6) -> list[LogicJournal]:
        stmt = (
            select(LogicJournal)
            .options(selectinload(LogicJournal.problem))
            .where(LogicJournal.user_id == user_id)
            .order_by(LogicJournal.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_progress_series(
        self,
        user_id: int,
        start_date: date,
        end_date: date,
    ) -> list[DailyLogicProgress]:
        stmt = (
            select(DailyLogicProgress)
            .where(
                DailyLogicProgress.user_id == user_id,
                DailyLogicProgress.progress_date >= start_date,
                DailyLogicProgress.progress_date <= end_date,
            )
            .order_by(DailyLogicProgress.progress_date.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
