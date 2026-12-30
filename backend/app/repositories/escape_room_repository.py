"""Repository layer for Logic Escape Room worlds, sessions, and unlocks."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import EscapeRoomStatus
from app.models.escape_room_session import EscapeRoomSession
from app.models.problem import Problem
from app.models.world import World
from app.models.world_unlock import WorldUnlock


class EscapeRoomRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_worlds(self) -> list[World]:
        stmt = select(World).where(World.is_active.is_(True)).order_by(World.order_index.asc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_world(self, world_id: int) -> World | None:
        stmt = select(World).where(World.id == world_id, World.is_active.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_world_by_slug(self, slug: str) -> World | None:
        stmt = select(World).where(World.slug == slug, World.is_active.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_session(self, user_id: int, world_id: int) -> EscapeRoomSession | None:
        stmt = (
            select(EscapeRoomSession)
            .options(selectinload(EscapeRoomSession.world), selectinload(EscapeRoomSession.problem))
            .where(
                EscapeRoomSession.user_id == user_id,
                EscapeRoomSession.world_id == world_id,
                EscapeRoomSession.status == EscapeRoomStatus.ACTIVE,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_session(self, user_id: int, session_id: int) -> EscapeRoomSession | None:
        stmt = (
            select(EscapeRoomSession)
            .options(selectinload(EscapeRoomSession.world), selectinload(EscapeRoomSession.problem))
            .where(
                EscapeRoomSession.user_id == user_id,
                EscapeRoomSession.id == session_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_session(self, session: EscapeRoomSession) -> None:
        self.db.add(session)

    async def get_user_unlock_ids(self, user_id: int) -> set[int]:
        stmt = select(WorldUnlock.world_id).where(WorldUnlock.user_id == user_id)
        result = await self.db.execute(stmt)
        return {row for row in result.scalars().all()}

    async def get_unlock(self, user_id: int, world_id: int) -> WorldUnlock | None:
        stmt = select(WorldUnlock).where(
            WorldUnlock.user_id == user_id,
            WorldUnlock.world_id == world_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_unlock(self, unlock: WorldUnlock) -> None:
        self.db.add(unlock)

    async def get_best_time(self, user_id: int, world_id: int) -> int | None:
        stmt = (
            select(EscapeRoomSession)
            .where(
                EscapeRoomSession.user_id == user_id,
                EscapeRoomSession.world_id == world_id,
                EscapeRoomSession.status == EscapeRoomStatus.ESCAPED,
            )
        )
        result = await self.db.execute(stmt)
        sessions = list(result.scalars().all())
        if not sessions:
            return None
        times = [
            int((s.completed_at - s.started_at).total_seconds())
            for s in sessions
            if s.completed_at
        ]
        return min(times) if times else None

    async def get_problem_by_slug(self, slug: str) -> Problem | None:
        stmt = select(Problem).where(Problem.slug == slug, Problem.is_published.is_(True))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_first_published_problem(self) -> Problem | None:
        stmt = select(Problem).where(Problem.is_published.is_(True)).limit(1)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
