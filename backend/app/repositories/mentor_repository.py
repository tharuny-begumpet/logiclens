"""Repository layer for the Mentor Panel."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import MockInterviewStatus, ProblemStatus, UserRole
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.mock_interview_session import MockInterviewSession
from app.models.user import User
from app.models.user_problem_status import UserProblemStatus


class MentorRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_students(self, search: str | None, limit: int = 50) -> list[User]:
        conditions = [User.role == UserRole.STUDENT, User.is_active.is_(True)]
        if search:
            needle = f"%{search.strip()}%"
            conditions.append(
                or_(User.full_name.ilike(needle), User.email.ilike(needle), User.username.ilike(needle))
            )
        stmt = (
            select(User)
            .where(*conditions)
            .order_by(User.xp.desc(), User.id.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_student_by_id(self, student_id: int) -> User | None:
        stmt = select(User).where(User.id == student_id, User.role == UserRole.STUDENT)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_solved_count(self, user_id: int) -> int:
        stmt = select(func.count(UserProblemStatus.id)).where(
            UserProblemStatus.user_id == user_id,
            UserProblemStatus.status == ProblemStatus.SOLVED,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_recent_replays(self, user_id: int, limit: int = 5) -> list[LogicReplay]:
        stmt = (
            select(LogicReplay)
            .options(selectinload(LogicReplay.problem))
            .where(LogicReplay.user_id == user_id)
            .order_by(LogicReplay.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_recent_journals(self, user_id: int, limit: int = 5) -> list[LogicJournal]:
        stmt = (
            select(LogicJournal)
            .where(LogicJournal.user_id == user_id)
            .order_by(LogicJournal.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_recent_interviews(self, user_id: int, limit: int = 5) -> list[MockInterviewSession]:
        stmt = (
            select(MockInterviewSession)
            .options(selectinload(MockInterviewSession.problem))
            .where(MockInterviewSession.user_id == user_id)
            .order_by(MockInterviewSession.started_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
