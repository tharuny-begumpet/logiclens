"""Repository for refresh tokens and password reset tokens (data access only)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_token import RefreshToken


class AuthTokenRepository:
    """Pure data-access layer for refresh and password reset tokens."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add_refresh_token(self, token: RefreshToken) -> RefreshToken:
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke_refresh_token(
        self,
        token: RefreshToken,
        *,
        revoked_at: datetime,
        replaced_by_jti: str | None = None,
    ) -> RefreshToken:
        token.revoked_at = revoked_at
        if replaced_by_jti is not None:
            token.replaced_by_jti = replaced_by_jti
        await self.db.flush()
        return token

    async def revoke_all_user_refresh_tokens(
        self,
        *,
        user_id: int,
        revoked_at: datetime,
    ) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )
        await self.db.execute(stmt)
        await self.db.flush()

    async def add_password_reset_token(
        self,
        token: PasswordResetToken,
    ) -> PasswordResetToken:
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_password_reset_token_by_hash(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None:
        stmt = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def invalidate_unused_reset_tokens(
        self,
        *,
        user_id: int,
        used_at: datetime,
    ) -> None:
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=used_at)
        )
        await self.db.execute(stmt)
        await self.db.flush()

    async def mark_reset_token_used(
        self,
        token: PasswordResetToken,
        *,
        used_at: datetime,
    ) -> PasswordResetToken:
        token.used_at = used_at
        await self.db.flush()
        return token
