"""Repository for users and initial learning/DNA records (data access only)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.user import User


class UserRepository:
    """Pure data-access layer for User and associated 1:1 profile rows."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_user(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user

    async def add_learning_memory(self, memory: LearningMemory) -> LearningMemory:
        self.db.add(memory)
        await self.db.flush()
        return memory

    async def add_logic_dna(self, dna: LogicDNA) -> LogicDNA:
        self.db.add(dna)
        await self.db.flush()
        return dna

    async def save_user(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user
