"""Repository layer for the Coding Workspace (custom problems, library, similar problems)."""

from __future__ import annotations

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.problem import Problem
from app.models.user_code_item import UserCodeItem


class CodingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_visible_problem(
        self,
        problem_id: int,
        owner_id: int | None = None,
    ) -> Problem | None:
        conditions = [Problem.id == problem_id]
        if owner_id is not None:
            conditions.append(
                or_(
                    Problem.is_published.is_(True),
                    and_(Problem.is_custom.is_(True), Problem.created_by == owner_id),
                )
            )
        else:
            conditions.append(Problem.is_published.is_(True))
        result = await self.db.execute(select(Problem).where(*conditions))
        return result.scalar_one_or_none()

    async def add_problem(self, problem: Problem) -> None:
        self.db.add(problem)

    async def similar_problems(
        self,
        problem: Problem,
        limit: int = 5,
    ) -> list[Problem]:
        tag_set = {str(tag) for tag in (problem.tags or []) if str(tag).strip()}
        published = await self.db.execute(
            select(Problem).where(
                Problem.is_published.is_(True),
                Problem.id != problem.id,
            ).limit(200)
        )
        candidates = list(published.scalars().all())
        scored: list[tuple[int, Problem]] = []
        for candidate in candidates:
            score = 0
            if candidate.pattern_category == problem.pattern_category:
                score += 2
            candidate_tags = {str(tag) for tag in (candidate.tags or [])}
            score += len(tag_set & candidate_tags)
            if candidate.topic == problem.topic:
                score += 1
            if score > 0:
                scored.append((score, candidate))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [problem for _, problem in scored[:limit]]

    async def list_code_items(
        self,
        user_id: int,
        kind: str | None = None,
    ) -> list[UserCodeItem]:
        conditions = [UserCodeItem.user_id == user_id]
        if kind:
            conditions.append(UserCodeItem.kind == kind)
        stmt = (
            select(UserCodeItem)
            .where(*conditions)
            .order_by(UserCodeItem.updated_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_code_item(
        self,
        user_id: int,
        item_id: int,
    ) -> UserCodeItem | None:
        stmt = select(UserCodeItem).where(
            UserCodeItem.user_id == user_id,
            UserCodeItem.id == item_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_code_item(self, item: UserCodeItem) -> None:
        self.db.add(item)
