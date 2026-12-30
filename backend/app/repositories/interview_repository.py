"""Repository layer for mock interview session persistence."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import ProblemDifficulty, ProblemStatus
from app.models.mock_interview_session import MockInterviewSession
from app.models.problem import Problem
from app.models.user_problem_status import UserProblemStatus


class InterviewRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_problem_by_id(self, problem_id: int) -> Problem | None:
        stmt = select(Problem).where(Problem.id == problem_id, Problem.is_published.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_published_problems(
        self,
        difficulty: ProblemDifficulty | None = None,
    ) -> list[Problem]:
        conditions = [Problem.is_published.is_(True)]
        if difficulty is not None:
            conditions.append(Problem.difficulty == difficulty)
        stmt = select(Problem).where(*conditions).order_by(Problem.id.asc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_solved_problem_ids(self, user_id: int) -> set[int]:
        stmt = select(UserProblemStatus.problem_id).where(
            UserProblemStatus.user_id == user_id,
            UserProblemStatus.status == ProblemStatus.SOLVED,
        )
        result = await self.db.execute(stmt)
        return {row for row in result.scalars().all()}

    async def add_session(self, session: MockInterviewSession) -> None:
        self.db.add(session)

    async def get_session(self, user_id: int, session_id: int) -> MockInterviewSession | None:
        stmt = (
            select(MockInterviewSession)
            .options(selectinload(MockInterviewSession.problem))
            .where(
                MockInterviewSession.user_id == user_id,
                MockInterviewSession.id == session_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_sessions(self, user_id: int, limit: int = 20) -> list[MockInterviewSession]:
        stmt = (
            select(MockInterviewSession)
            .options(selectinload(MockInterviewSession.problem))
            .where(MockInterviewSession.user_id == user_id)
            .order_by(MockInterviewSession.started_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
