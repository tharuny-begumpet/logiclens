"""Repository layer for Gamification: leaderboard, achievements, and XP queries."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.achievement import Achievement
from app.models.enums import EscapeRoomStatus, ProblemStatus, UserRole
from app.models.escape_room_session import EscapeRoomSession
from app.models.user import User
from app.models.user_achievement import UserAchievement
from app.models.user_problem_status import UserProblemStatus


class GamificationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def leaderboard_all_time(self, limit: int) -> list[tuple[User, int, int]]:
        """Return (User, problems_solved, worlds_escaped) ordered by xp desc."""
        solved_sub = (
            select(UserProblemStatus.user_id, func.count(UserProblemStatus.id).label("solved"))
            .where(UserProblemStatus.status == ProblemStatus.SOLVED)
            .group_by(UserProblemStatus.user_id)
            .subquery()
        )
        escaped_sub = (
            select(EscapeRoomSession.user_id, func.count(EscapeRoomSession.id).label("escaped"))
            .where(EscapeRoomSession.status == EscapeRoomStatus.ESCAPED)
            .group_by(EscapeRoomSession.user_id)
            .subquery()
        )
        stmt = (
            select(User, solved_sub.c.solved, escaped_sub.c.escaped)
            .outerjoin(solved_sub, User.id == solved_sub.c.user_id)
            .outerjoin(escaped_sub, User.id == escaped_sub.c.user_id)
            .where(User.is_active.is_(True))
            .order_by(User.xp.desc(), User.id.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return [(row[0], int(row[1] or 0), int(row[2] or 0)) for row in result.all()]

    async def leaderboard_weekly(self, limit: int) -> list[tuple[User, int, int]]:
        from app.models.daily_logic_progress import DailyLogicProgress

        week_start = date.today() - timedelta(days=6)
        weekly_xp_sub = (
            select(
                DailyLogicProgress.user_id,
                func.coalesce(func.sum(DailyLogicProgress.xp_earned), 0).label("weekly_xp"),
            )
            .where(DailyLogicProgress.progress_date >= week_start)
            .group_by(DailyLogicProgress.user_id)
            .subquery()
        )
        solved_sub = (
            select(UserProblemStatus.user_id, func.count(UserProblemStatus.id).label("solved"))
            .where(UserProblemStatus.status == ProblemStatus.SOLVED)
            .group_by(UserProblemStatus.user_id)
            .subquery()
        )
        escaped_sub = (
            select(EscapeRoomSession.user_id, func.count(EscapeRoomSession.id).label("escaped"))
            .where(EscapeRoomSession.status == EscapeRoomStatus.ESCAPED)
            .group_by(EscapeRoomSession.user_id)
            .subquery()
        )
        stmt = (
            select(User, solved_sub.c.solved, escaped_sub.c.escaped)
            .join(weekly_xp_sub, User.id == weekly_xp_sub.c.user_id)
            .outerjoin(solved_sub, User.id == solved_sub.c.user_id)
            .outerjoin(escaped_sub, User.id == escaped_sub.c.user_id)
            .where(User.is_active.is_(True))
            .order_by(weekly_xp_sub.c.weekly_xp.desc(), User.id.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return [(row[0], int(row[1] or 0), int(row[2] or 0)) for row in result.all()]

    async def all_time_rank_for_user(self, user_id: int) -> int:
        stmt = select(func.count(User.id)).where(
            User.is_active.is_(True),
            User.xp > select(User.xp).where(User.id == user_id).scalar_subquery(),
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0) + 1

    async def get_all_achievements(self) -> list[Achievement]:
        stmt = select(Achievement).where(Achievement.is_active.is_(True)).order_by(Achievement.id.asc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_achievement_ids(self, user_id: int) -> dict[int, UserAchievement]:
        stmt = select(UserAchievement).where(UserAchievement.user_id == user_id)
        result = await self.db.execute(stmt)
        return {row.achievement_id: row for row in result.scalars().all()}

    async def add_user_achievement(self, row: UserAchievement) -> None:
        self.db.add(row)

    async def get_solved_count(self, user_id: int) -> int:
        stmt = select(func.count(UserProblemStatus.id)).where(
            UserProblemStatus.user_id == user_id,
            UserProblemStatus.status == ProblemStatus.SOLVED,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_escaped_world_count(self, user_id: int) -> int:
        stmt = select(func.count(EscapeRoomSession.id)).where(
            EscapeRoomSession.user_id == user_id,
            EscapeRoomSession.status == EscapeRoomStatus.ESCAPED,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_journal_count(self, user_id: int) -> int:
        from app.models.logic_journal import LogicJournal
        stmt = select(func.count(LogicJournal.id)).where(LogicJournal.user_id == user_id)
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_card_unlock_count(self, user_id: int) -> int:
        from app.models.user_logic_card import UserLogicCard
        stmt = select(func.count(UserLogicCard.id)).where(UserLogicCard.user_id == user_id)
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_completed_interview_count(self, user_id: int) -> int:
        from app.models.enums import MockInterviewStatus
        from app.models.mock_interview_session import MockInterviewSession
        stmt = select(func.count(MockInterviewSession.id)).where(
            MockInterviewSession.user_id == user_id,
            MockInterviewSession.status == MockInterviewStatus.COMPLETED,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one() or 0)
