"""Repository layer for the Admin Panel."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.achievement import Achievement
from app.models.enums import EscapeRoomStatus, MockInterviewStatus, ProblemStatus, UserRole
from app.models.escape_room_session import EscapeRoomSession
from app.models.logic_replay import LogicReplay
from app.models.mock_interview_session import MockInterviewSession
from app.models.problem import Problem
from app.models.user import User
from app.models.user_problem_status import UserProblemStatus


class AdminRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def count_users_by_role(self) -> dict[str, int]:
        stmt = select(User.role, func.count(User.id)).group_by(User.role)
        result = await self.db.execute(stmt)
        return {str(role): int(count) for role, count in result.all()}

    async def count_table(self, model) -> int:
        stmt = select(func.count(model.id))
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def count_active_users_this_week(self) -> int:
        from datetime import date, timedelta
        week_start = date.today() - timedelta(days=6)
        stmt = select(func.count(User.id)).where(
            User.is_active.is_(True),
            User.last_active_date >= week_start,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def list_users(self, search: str | None, limit: int = 100) -> list[User]:
        conditions = [User.is_active.is_(True)]
        if search:
            needle = f"%{search.strip()}%"
            conditions.append(
                or_(User.full_name.ilike(needle), User.email.ilike(needle), User.username.ilike(needle))
            )
        stmt = select(User).where(*conditions).order_by(User.created_at.desc()).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id, User.is_active.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def count_admins(self) -> int:
        stmt = select(func.count(User.id)).where(User.role == UserRole.ADMIN, User.is_active.is_(True))
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_problem_by_id(self, problem_id: int) -> Problem | None:
        stmt = select(Problem).where(Problem.id == problem_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_problem_by_slug(self, slug: str) -> Problem | None:
        stmt = select(Problem).where(Problem.slug == slug)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_problem(self, problem: Problem) -> None:
        self.db.add(problem)

    async def get_achievement_by_id(self, achievement_id: int) -> Achievement | None:
        stmt = select(Achievement).where(Achievement.id == achievement_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_achievement_by_slug(self, slug: str) -> Achievement | None:
        stmt = select(Achievement).where(Achievement.slug == slug)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_achievement(self, achievement: Achievement) -> None:
        self.db.add(achievement)
