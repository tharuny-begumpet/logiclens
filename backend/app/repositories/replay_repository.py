"""Repository layer for Logic Replay persistence."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.logic_replay import LogicReplay
from app.models.problem import Problem
from app.models.workspace_session import WorkspaceSession


class ReplayRepository:
    """Data-access layer powering /api/v1/replays endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_session_row(self, user_id: int, problem_id: int) -> WorkspaceSession | None:
        stmt = select(WorkspaceSession).where(
            WorkspaceSession.user_id == user_id,
            WorkspaceSession.problem_id == problem_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_problem_by_id(self, problem_id: int) -> Problem | None:
        stmt = select(Problem).where(Problem.id == problem_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_replay_for_problem(
        self,
        user_id: int,
        problem_id: int,
    ) -> LogicReplay | None:
        stmt = select(LogicReplay).where(
            LogicReplay.user_id == user_id,
            LogicReplay.problem_id == problem_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_replays(
        self,
        user_id: int,
        *,
        problem_id: int | None = None,
        pattern: str | None = None,
        limit: int = 50,
    ) -> list[LogicReplay]:
        conditions = [LogicReplay.user_id == user_id]
        if problem_id is not None:
            conditions.append(LogicReplay.problem_id == problem_id)
        if pattern:
            conditions.append(func.lower(Problem.pattern_category) == pattern.strip().lower())
        stmt = (
            select(LogicReplay)
            .options(selectinload(LogicReplay.problem))
            .join(Problem, LogicReplay.problem_id == Problem.id, isouter=True)
            .where(*conditions)
            .order_by(LogicReplay.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_replay(self, user_id: int, replay_id: int) -> LogicReplay | None:
        stmt = (
            select(LogicReplay)
            .options(selectinload(LogicReplay.problem))
            .where(LogicReplay.user_id == user_id, LogicReplay.id == replay_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_replay(self, replay: LogicReplay) -> None:
        self.db.add(replay)
