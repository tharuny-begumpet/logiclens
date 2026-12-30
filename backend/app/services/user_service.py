"""User profile service owning business logic and transaction boundaries."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserProfileUpdateRequest


class UserService:
    """Service managing authenticated user profile reads and updates."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)

    async def get_profile(self, user_id: int) -> User:
        user = await self.user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )
        return user

    async def update_profile(self, user: User, payload: UserProfileUpdateRequest) -> User:
        updates = payload.model_dump(exclude_unset=True)
        for field_name, value in updates.items():
            # Prevent nulling out required non-nullable fields explicitly.
            if field_name in {"full_name", "preferred_language", "ai_persona_default"} and value is None:
                continue
            setattr(user, field_name, value)

        try:
            await self.user_repo.save_user(user)
            await self.db.commit()
            await self.db.refresh(user)
            return user
        except Exception:
            await self.db.rollback()
            raise
