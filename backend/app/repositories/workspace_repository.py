"""Repository layer for 3-stage workspace session persistence."""

from __future__ import annotations

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.problem import Problem
from app.models.user_problem_status import UserProblemStatus
from app.models.workspace_session import WorkspaceSession


class WorkspaceRepository:
    """Data-access layer powering the workspace endpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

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
                    and_(Problem.is_custom.is_(True), Problem.created_by == owner_id),
                )
            )
        else:
            conditions.append(Problem.is_published.is_(True))
        stmt = select(Problem).where(*conditions)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session(self, user_id: int, problem_id: int) -> WorkspaceSession | None:
        stmt = select(WorkspaceSession).where(
            WorkspaceSession.user_id == user_id,
            WorkspaceSession.problem_id == problem_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_session(self, session_row: WorkspaceSession) -> None:
        self.db.add(session_row)

    async def get_user_problem_status(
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

    async def add_user_problem_status(self, row: UserProblemStatus) -> None:
        self.db.add(row)
