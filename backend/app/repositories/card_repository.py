"""Repository layer for collectible Logic Card catalog and unlocks."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ProblemStatus
from app.models.logic_card_definition import LogicCardDefinition
from app.models.problem import Problem
from app.models.user_logic_card import UserLogicCard
from app.models.user_problem_status import UserProblemStatus


class CardRepository:
    """Data-access layer powering /api/v1/cards endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_all_definitions(self) -> list[LogicCardDefinition]:
        stmt = (
            select(LogicCardDefinition)
            .where(LogicCardDefinition.is_active.is_(True))
            .order_by(LogicCardDefinition.id.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_definition(self, card_id: int) -> LogicCardDefinition | None:
        stmt = select(LogicCardDefinition).where(LogicCardDefinition.id == card_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_unlocks(self, user_id: int) -> dict[int, UserLogicCard]:
        stmt = select(UserLogicCard).where(UserLogicCard.user_id == user_id)
        result = await self.db.execute(stmt)
        return {row.card_id: row for row in result.scalars().all()}

    async def add_unlock(self, row: UserLogicCard) -> None:
        self.db.add(row)

    async def solved_pattern_counts(self, user_id: int) -> dict[str, int]:
        stmt = (
            select(Problem.pattern_category, func.count(UserProblemStatus.id))
            .join(Problem, UserProblemStatus.problem_id == Problem.id)
            .where(
                UserProblemStatus.user_id == user_id,
                UserProblemStatus.status == ProblemStatus.SOLVED,
            )
            .group_by(Problem.pattern_category)
        )
        result = await self.db.execute(stmt)
        return {str(pattern): int(count) for pattern, count in result.all()}
