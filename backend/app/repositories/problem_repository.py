"""Repository layer for the problem library, roadmap, and revision data access."""

from __future__ import annotations

from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import ProblemDifficulty, ProblemStatus, ProgrammingLanguage
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.problem import Problem
from app.models.user_problem_status import UserProblemStatus


class ProblemRepository:
    """Data-access layer powering Module 4 library, roadmap, and revision endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _status_join_condition(self, user_id: int):
        return and_(
            UserProblemStatus.problem_id == Problem.id,
            UserProblemStatus.user_id == user_id,
        )

    def _build_filters(
        self,
        *,
        language: ProgrammingLanguage | None,
        difficulty: ProblemDifficulty | None,
        topic: str | None,
        pattern: str | None,
        status_filter: ProblemStatus | None,
        search: str | None,
        user_id: int,
        include_custom: bool = False,
    ) -> list:
        if include_custom:
            visibility = or_(
                Problem.is_published.is_(True),
                and_(
                    Problem.is_custom.is_(True),
                    Problem.created_by == user_id,
                ),
            )
            conditions = [visibility]
        else:
            conditions = [Problem.is_published.is_(True)]
        if difficulty is not None:
            conditions.append(Problem.difficulty == difficulty)
        if topic:
            conditions.append(func.lower(Problem.topic) == topic.strip().lower())
        if pattern:
            conditions.append(func.lower(Problem.pattern_category) == pattern.strip().lower())
        if language is not None:
            conditions.append(cast(Problem.languages, String).ilike(f'%"{language.value}"%'))
        if status_filter is not None:
            if status_filter == ProblemStatus.UNSOLVED:
                conditions.append(
                    or_(
                        UserProblemStatus.id.is_(None),
                        UserProblemStatus.status == ProblemStatus.UNSOLVED,
                    )
                )
            else:
                conditions.append(UserProblemStatus.status == status_filter)
        if search:
            needle = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Problem.title.ilike(needle),
                    Problem.slug.ilike(needle),
                    Problem.description.ilike(needle),
                )
            )
        return conditions

    async def list_problems(
        self,
        *,
        user_id: int,
        language: ProgrammingLanguage | None = None,
        difficulty: ProblemDifficulty | None = None,
        topic: str | None = None,
        pattern: str | None = None,
        status_filter: ProblemStatus | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 12,
        include_custom: bool = False,
    ) -> tuple[list[tuple[Problem, UserProblemStatus | None]], int]:
        conditions = self._build_filters(
            language=language,
            difficulty=difficulty,
            topic=topic,
            pattern=pattern,
            status_filter=status_filter,
            search=search,
            user_id=user_id,
            include_custom=include_custom,
        )
        base = (
            select(Problem, UserProblemStatus)
            .outerjoin(UserProblemStatus, self._status_join_condition(user_id))
            .where(*conditions)
        )
        rows_stmt = base.order_by(Problem.id.asc()).offset(offset).limit(limit)
        rows_result = await self.db.execute(rows_stmt)
        rows = [(row[0], row[1]) for row in rows_result.all()]

        count_stmt = (
            select(func.count(Problem.id))
            .outerjoin(UserProblemStatus, self._status_join_condition(user_id))
            .where(*conditions)
        )
        count_result = await self.db.execute(count_stmt)
        total = int(count_result.scalar_one() or 0)
        return rows, total

    async def get_problem_by_id(
        self,
        problem_id: int,
        *,
        owner_id: int | None = None,
    ) -> Problem | None:
        conditions = [Problem.id == problem_id]
        if owner_id is not None:
            conditions.append(
                or_(
                    Problem.is_published.is_(True),
                    and_(
                        Problem.is_custom.is_(True),
                        Problem.created_by == owner_id,
                    ),
                )
            )
        else:
            conditions.append(Problem.is_published.is_(True))
        stmt = select(Problem).where(*conditions)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_published_problems(self) -> list[Problem]:
        stmt = (
            select(Problem)
            .where(Problem.is_published.is_(True))
            .order_by(Problem.id.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_status_rows(self, user_id: int) -> list[UserProblemStatus]:
        stmt = select(UserProblemStatus).where(UserProblemStatus.user_id == user_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_status(
        self,
        user_id: int,
        problem_id: int,
    ) -> UserProblemStatus | None:
        stmt = select(UserProblemStatus).where(
            UserProblemStatus.user_id == user_id,
            UserProblemStatus.problem_id == problem_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_replays(self, user_id: int, limit: int = 200) -> list[LogicReplay]:
        stmt = (
            select(LogicReplay)
            .options(selectinload(LogicReplay.problem))
            .where(LogicReplay.user_id == user_id)
            .order_by(LogicReplay.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_replays_for_problem(
        self,
        user_id: int,
        problem_id: int,
    ) -> list[LogicReplay]:
        stmt = (
            select(LogicReplay)
            .where(
                LogicReplay.user_id == user_id,
                LogicReplay.problem_id == problem_id,
            )
            .order_by(LogicReplay.updated_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_journals(self, user_id: int, limit: int = 50) -> list[LogicJournal]:
        stmt = (
            select(LogicJournal)
            .options(selectinload(LogicJournal.problem))
            .where(LogicJournal.user_id == user_id)
            .order_by(LogicJournal.updated_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
