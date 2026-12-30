"""Async integration tests for Module 2: Auth, JWT Rotation, RBAC, and Profile."""

from __future__ import annotations

import re
from collections.abc import AsyncGenerator
from datetime import timedelta

import pytest
import pytest_asyncio
from fastapi import Depends
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import Settings, settings
from app.core.dependencies import require_role
from app.core.security import hash_token, utc_now
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.enums import UserRole
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_token import RefreshToken
from app.models.user import User


@pytest_asyncio.fixture
async def db_session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_sqlite_fks(dbapi_conn: object, _conn_record: object) -> None:
        cursor = dbapi_conn.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    try:
        yield session_factory
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def client(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncClient, None]:
    test_app = create_app()

    # Temporary test-only endpoints to exercise require_role() guards.
    @test_app.get("/_test/mentor-only")
    async def _mentor_only(
        user: User = Depends(require_role(UserRole.MENTOR, UserRole.ADMIN)),
    ) -> dict[str, str]:
        return {"role": user.role.value}

    @test_app.get("/_test/admin-only")
    async def _admin_only(
        user: User = Depends(require_role(UserRole.ADMIN)),
    ) -> dict[str, str]:
        return {"role": user.role.value}

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    test_app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


async def _register_user(
    client: AsyncClient,
    *,
    email: str = "student@logiclens.dev",
    username: str = "logic_student",
    full_name: str = "Ada Lovelace",
    password: str = "StrongPass123!",
    preferred_language: str = "python",
) -> dict:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": full_name,
            "password": password,
            "preferred_language": preferred_language,
            "role": "admin",  # Attempted privilege escalation must be ignored
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_register_initializes_memory_and_dna_atomically(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    data = await _register_user(client, preferred_language="cpp")
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "student"
    assert data["user"]["preferred_language"] == "cpp"
    assert data["user"]["ai_persona_default"] == "socratic_guide"

    user_id = data["user"]["id"]
    async with db_session_factory() as session:
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        assert user.password_hash.startswith("$2b$")
        memory = (
            await session.execute(select(LearningMemory).where(LearningMemory.user_id == user_id))
        ).scalar_one_or_none()
        dna = (
            await session.execute(select(LogicDNA).where(LogicDNA.user_id == user_id))
        ).scalar_one_or_none()
        refresh_rows = (
            (await session.execute(select(RefreshToken).where(RefreshToken.user_id == user_id)))
            .scalars()
            .all()
        )
        assert memory is not None and memory.weak_patterns == []
        assert dna is not None and dna.skill_vector == {}
        assert len(refresh_rows) == 1
        assert refresh_rows[0].token_hash == hash_token(data["refresh_token"])

    # Duplicate email and duplicate username return 409.
    dup_email = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "STUDENT@logiclens.dev",
            "username": "other_user",
            "full_name": "Other User",
            "password": "StrongPass123!",
        },
    )
    assert dup_email.status_code == 409

    dup_username = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@logiclens.dev",
            "username": "logic_student",
            "full_name": "Other User",
            "password": "StrongPass123!",
        },
    )
    assert dup_username.status_code == 409


async def test_login_and_inactive_user_rejection(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _register_user(client)

    bad_pw = await client.post(
        "/api/v1/auth/login",
        json={"email": "student@logiclens.dev", "password": "wrong"},
    )
    assert bad_pw.status_code == 401

    ok = await client.post(
        "/api/v1/auth/login",
        json={"email": "STUDENT@logiclens.dev", "password": "StrongPass123!"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "student@logiclens.dev"

    async with db_session_factory() as session:
        user = (
            await session.execute(select(User).where(User.email == "student@logiclens.dev"))
        ).scalar_one()
        user.is_active = False
        await session.commit()

    deactivated = await client.post(
        "/api/v1/auth/login",
        json={"email": "student@logiclens.dev", "password": "StrongPass123!"},
    )
    assert deactivated.status_code == 403


async def test_refresh_rotation_reuse_detection_and_logout(client: AsyncClient) -> None:
    reg = await _register_user(client)
    first_refresh = reg["refresh_token"]

    rotated = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Replaying first_refresh triggers reuse detection and revokes second_refresh too.
    replay = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert replay.status_code == 401
    assert "reuse" in replay.json()["detail"].lower()

    revoked_new = await client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert revoked_new.status_code == 401

    # Fresh login -> logout invalidates token -> repeat logout is idempotent.
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "student@logiclens.dev", "password": "StrongPass123!"},
    )
    active_refresh = login_resp.json()["refresh_token"]
    logout_resp = await client.post("/api/v1/auth/logout", json={"refresh_token": active_refresh})
    assert logout_resp.status_code == 200

    logout_again = await client.post("/api/v1/auth/logout", json={"refresh_token": active_refresh})
    assert logout_again.status_code == 200

    after_logout = await client.post("/api/v1/auth/refresh", json={"refresh_token": active_refresh})
    assert after_logout.status_code == 401


async def test_forgot_and_reset_password_flow(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "APP_ENV", "development")
    reg = await _register_user(client)
    existing_refresh = reg["refresh_token"]

    # Unknown email returns same generic 200.
    unknown = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@logiclens.dev"},
    )
    assert unknown.status_code == 200

    forgot = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "student@logiclens.dev"},
    )
    assert forgot.status_code == 200
    assert forgot.json()["message"] == unknown.json()["message"]

    out = capsys.readouterr().out
    match = re.search(r"/reset-password\?token=([A-Za-z0-9\-_]+)", out)
    assert match is not None, f"Reset link not logged in dev output: {out!r}"
    reset_token = match.group(1)

    reset_ok = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewStrongPassword456!"},
    )
    assert reset_ok.status_code == 200

    # Reusing reset token fails.
    reset_again = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherPassword789!"},
    )
    assert reset_again.status_code == 400

    # Existing refresh token was revoked by password reset.
    old_session = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": existing_refresh},
    )
    assert old_session.status_code == 401

    # Old password fails, new password succeeds.
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "student@logiclens.dev", "password": "StrongPass123!"},
        )
    ).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "student@logiclens.dev", "password": "NewStrongPassword456!"},
        )
    ).status_code == 200

    # Expired reset token fails.
    forgot_2 = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "student@logiclens.dev"},
    )
    assert forgot_2.status_code == 200
    out_2 = capsys.readouterr().out
    match_2 = re.search(r"/reset-password\?token=([A-Za-z0-9\-_]+)", out_2)
    assert match_2 is not None
    expired_token = match_2.group(1)

    async with db_session_factory() as session:
        row = (
            await session.execute(
                select(PasswordResetToken).where(
                    PasswordResetToken.token_hash == hash_token(expired_token)
                )
            )
        ).scalar_one()
        row.expires_at = utc_now() - timedelta(minutes=5)
        await session.commit()

    expired_resp = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": expired_token, "new_password": "YetAnotherPassword1!"},
    )
    assert expired_resp.status_code == 400


async def test_profile_and_rbac_guards(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    reg = await _register_user(client)
    access_token = reg["access_token"]
    refresh_token = reg["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Unauthenticated and wrong token type rejected.
    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (
        await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {refresh_token}"},
        )
    ).status_code == 401

    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "logic_student"

    bad_avatar = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"avatar_url": "javascript:alert(1)"},
    )
    assert bad_avatar.status_code == 422

    updated = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "full_name": "Ada Byron",
            "preferred_language": "java",
            "ai_persona_default": "strict_interviewer",
            "bio": "Practicing graph algorithms.",
            "avatar_url": "https://example.com/ada.png",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["full_name"] == "Ada Byron"
    assert body["preferred_language"] == "java"
    assert body["ai_persona_default"] == "strict_interviewer"
    assert body["bio"] == "Practicing graph algorithms."
    assert body["avatar_url"] == "https://example.com/ada.png"

    # RBAC: student denied mentor/admin routes.
    assert (await client.get("/_test/mentor-only")).status_code == 401
    assert (await client.get("/_test/mentor-only", headers=headers)).status_code == 403
    assert (await client.get("/_test/admin-only", headers=headers)).status_code == 403

    # Promote to mentor -> mentor route passes, admin route still 403.
    async with db_session_factory() as session:
        user = (
            await session.execute(select(User).where(User.email == "student@logiclens.dev"))
        ).scalar_one()
        user.role = UserRole.MENTOR
        await session.commit()

    assert (await client.get("/_test/mentor-only", headers=headers)).status_code == 200
    assert (await client.get("/_test/admin-only", headers=headers)).status_code == 403

    # Promote to admin -> admin route passes.
    async with db_session_factory() as session:
        user = (
            await session.execute(select(User).where(User.email == "student@logiclens.dev"))
        ).scalar_one()
        user.role = UserRole.ADMIN
        await session.commit()

    assert (await client.get("/_test/admin-only", headers=headers)).status_code == 200


def test_production_rejects_default_jwt_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(APP_ENV="production")
