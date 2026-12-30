"""Authentication service owning business logic and transaction boundaries."""

from __future__ import annotations

import logging
from datetime import timedelta

import jwt
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    ensure_utc,
    generate_opaque_token,
    hash_password,
    hash_token,
    utc_now,
    verify_password,
)
from app.models.enums import AIPersona, UserRole
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.auth_token_repository import AuthTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserSummary,
)

logger = logging.getLogger("logiclens.auth")


class AuthService:
    """Service managing registration, JWT issuance/rotation, logout, and password reset."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = AuthTokenRepository(db)

    async def _issue_token_pair(self, user: User) -> TokenResponse:
        access_token, _, _ = create_access_token(user_id=user.id, role=user.role.value)
        refresh_token, refresh_jti, refresh_expires_at = create_refresh_token(
            user_id=user.id,
            role=user.role.value,
        )
        await self.token_repo.add_refresh_token(
            RefreshToken(
                user_id=user.id,
                jti=refresh_jti,
                token_hash=hash_token(refresh_token),
                expires_at=refresh_expires_at,
            )
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserSummary.model_validate(user),
        )

    async def register(self, payload: RegisterRequest) -> TokenResponse:
        """Create a student account, LearningMemory, LogicDNA, and initial tokens atomically."""
        if await self.user_repo.get_by_email(payload.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        if await self.user_repo.get_by_username(payload.username) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This username is already taken.",
            )

        user = User(
            email=payload.email,
            username=payload.username,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role=UserRole.STUDENT,
            preferred_language=payload.preferred_language,
            ai_persona_default=AIPersona.SOCRATIC_GUIDE,
            is_active=True,
        )
        try:
            await self.user_repo.add_user(user)
            await self.user_repo.add_learning_memory(
                LearningMemory(
                    user_id=user.id,
                    weak_patterns=[],
                    strong_patterns=[],
                    common_mistakes=[],
                )
            )
            await self.user_repo.add_logic_dna(
                LogicDNA(
                    user_id=user.id,
                    skill_vector={},
                )
            )
            response = await self._issue_token_pair(user)
            await self.db.commit()
            return response
        except IntegrityError as exc:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email or username already exists.",
            ) from exc
        except Exception:
            await self.db.rollback()
            raise

    async def login(self, payload: LoginRequest) -> TokenResponse:
        """Authenticate user credentials and issue a new access/refresh token pair."""
        invalid = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        user = await self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise invalid
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )

        try:
            response = await self._issue_token_pair(user)
            await self.db.commit()
            return response
        except Exception:
            await self.db.rollback()
            raise

    async def refresh(self, raw_refresh_token: str) -> TokenResponse:
        """Validate and rotate a refresh token with reuse detection."""
        invalid = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        try:
            payload = decode_token(raw_refresh_token, expected_type="refresh")
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, ValueError, TypeError):
            raise invalid

        stored = await self.token_repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
        if stored is None or stored.user_id != user_id:
            raise invalid

        now = utc_now()
        if stored.revoked_at is not None:
            # Refresh token reuse detected: revoke all active sessions for this user.
            try:
                await self.token_repo.revoke_all_user_refresh_tokens(
                    user_id=stored.user_id,
                    revoked_at=now,
                )
                await self.db.commit()
            except Exception:
                await self.db.rollback()
                raise
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected. All sessions have been revoked.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if ensure_utc(stored.expires_at) <= now:
            raise invalid

        user = await self.user_repo.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise invalid

        try:
            access_token, _, _ = create_access_token(user_id=user.id, role=user.role.value)
            new_refresh_token, new_jti, new_expires_at = create_refresh_token(
                user_id=user.id,
                role=user.role.value,
            )
            await self.token_repo.revoke_refresh_token(
                stored,
                revoked_at=now,
                replaced_by_jti=new_jti,
            )
            await self.token_repo.add_refresh_token(
                RefreshToken(
                    user_id=user.id,
                    jti=new_jti,
                    token_hash=hash_token(new_refresh_token),
                    expires_at=new_expires_at,
                )
            )
            await self.db.commit()
            return TokenResponse(
                access_token=access_token,
                refresh_token=new_refresh_token,
                token_type="bearer",
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                user=UserSummary.model_validate(user),
            )
        except Exception:
            await self.db.rollback()
            raise

    async def logout(self, raw_refresh_token: str) -> None:
        """Invalidate the provided refresh token (idempotent)."""
        stored = await self.token_repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
        if stored is None or stored.revoked_at is not None:
            return
        try:
            await self.token_repo.revoke_refresh_token(stored, revoked_at=utc_now())
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise

    async def forgot_password(self, payload: ForgotPasswordRequest) -> str:
        """Generate a single-use password reset token and log the link in dev mode."""
        generic_message = (
            "If an account exists for that email, a password reset link has been sent."
        )
        user = await self.user_repo.get_by_email(payload.email)
        if user is None or not user.is_active:
            return generic_message

        now = utc_now()
        raw_token = generate_opaque_token(32)
        expires_at = now + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)
        try:
            await self.token_repo.invalidate_unused_reset_tokens(
                user_id=user.id,
                used_at=now,
            )
            await self.token_repo.add_password_reset_token(
                PasswordResetToken(
                    user_id=user.id,
                    token_hash=hash_token(raw_token),
                    expires_at=expires_at,
                )
            )
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise

        reset_link = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/reset-password?token={raw_token}"
        if settings.is_dev_mode:
            logger.info("Password reset link for %s: %s", user.email, reset_link)
            print(f"[DEV] Password reset link for {user.email}: {reset_link}", flush=True)
        return generic_message

    async def reset_password(self, payload: ResetPasswordRequest) -> None:
        """Reset a user's password with a valid single-use reset token and revoke sessions."""
        invalid = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )
        stored = await self.token_repo.get_password_reset_token_by_hash(hash_token(payload.token))
        if stored is None or stored.used_at is not None:
            raise invalid

        now = utc_now()
        if ensure_utc(stored.expires_at) <= now:
            raise invalid

        user = await self.user_repo.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise invalid

        try:
            user.password_hash = hash_password(payload.new_password)
            await self.user_repo.save_user(user)
            await self.token_repo.mark_reset_token_used(stored, used_at=now)
            await self.token_repo.revoke_all_user_refresh_tokens(user_id=user.id, revoked_at=now)
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise
