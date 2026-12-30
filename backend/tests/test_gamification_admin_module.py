"""Async integration tests for Module 9: Achievements, Leaderboard, Mentor & Admin panels."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from scripts.seed_achievements import SEED_ACHIEVEMENTS
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.achievement import Achievement
from app.models.enums import ProblemDifficulty, ProblemStatus, UserRole
from app.models.problem import Problem
from app.models.user import User
from app.models.user_achievement import UserAchievement
from app.models.user_problem_status import UserProblemStatus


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

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    test_app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


async def _register_and_headers(
    client: AsyncClient,
    email: str,
    username: str,
) -> tuple[int, dict[str, str]]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Gam Tester",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


async def _seed_achievements(db_session_factory) -> None:
    async with db_session_factory() as session:
        for payload in SEED_ACHIEVEMENTS:
            session.add(Achievement(
                slug=str(payload["slug"]),
                name=str(payload["name"]),
                description=str(payload["description"]),
                category=str(payload["category"]),
                icon=str(payload["icon"]),
                xp_reward=int(payload["xp_reward"]),
                coin_reward=int(payload["coin_reward"]),
                title_reward=payload.get("title_reward"),
                criteria_json=dict(payload["criteria_json"]),
                is_active=True,
            ))
        await session.commit()


async def _seed_problem(db_session_factory, slug: str = "gam-problem") -> int:
    async with db_session_factory() as session:
        problem = Problem(
            slug=slug,
            title="Gamification Problem",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Arrays",
            languages=["python"],
            description="Test.",
            constraints=[],
            examples=[],
            starter_templates={"python": "pass"},
            test_cases=[{"input": "1", "expected_output": "1"}],
            is_published=True,
        )
        session.add(problem)
        await session.commit()
        return problem.id


async def test_module9_requires_auth(client: AsyncClient) -> None:
    paths = [
        ("GET", "/api/v1/gamification/leaderboard", None),
        ("GET", "/api/v1/gamification/achievements", None),
        ("PATCH", "/api/v1/gamification/profile/title", {"title": "Solver"}),
        ("GET", "/api/v1/mentor/students", None),
        ("GET", "/api/v1/mentor/students/1", None),
        ("GET", "/api/v1/admin/overview", None),
        ("GET", "/api/v1/admin/users", None),
        ("PATCH", "/api/v1/admin/users/1/role", {"role": "student"}),
        ("POST", "/api/v1/admin/problems", None),
        ("PATCH", "/api/v1/admin/problems/1", None),
        ("DELETE", "/api/v1/admin/problems/1", None),
        ("POST", "/api/v1/admin/achievements", None),
        ("PATCH", "/api/v1/admin/achievements/1", None),
    ]
    for method, path, body in paths:
        resp = await client.request(method, path, json=body)
        assert resp.status_code == 401, (method, path, resp.status_code)


async def test_leaderboard_ranking_and_own_rank(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    low_id, low_headers = await _register_and_headers(client, "lb-low@test.dev", "lb_low")
    high_id, high_headers = await _register_and_headers(client, "lb-high@test.dev", "lb_high")

    async with db_session_factory() as session:
        low = (await session.execute(select(User).where(User.id == low_id))).scalar_one()
        high = (await session.execute(select(User).where(User.id == high_id))).scalar_one()
        low.xp = 100
        high.xp = 900
        await session.commit()

    resp = await client.get("/api/v1/gamification/leaderboard", headers=high_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["timeframe"] == "all_time"
    assert data["items"][0]["user_id"] == high_id
    assert data["items"][0]["rank"] == 1
    assert data["items"][0]["xp"] == 900

    limited = await client.get(
        "/api/v1/gamification/leaderboard?limit=1", headers=low_headers
    )
    limited_data = limited.json()
    assert len(limited_data["items"]) == 1
    assert limited_data["items"][0]["user_id"] == high_id
    assert limited_data["own_rank"] is not None
    assert limited_data["own_rank"]["user_id"] == low_id
    assert limited_data["own_rank"]["rank"] == 2

    weekly = await client.get(
        "/api/v1/gamification/leaderboard?timeframe=weekly", headers=high_headers
    )
    assert weekly.status_code == 200
    assert weekly.json()["timeframe"] == "weekly"


async def test_achievements_unlock_equip_title_and_idempotency(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "ach@test.dev", "ach_user")
    problem_id = await _seed_problem(db_session_factory)
    await _seed_achievements(db_session_factory)

    locked = (await client.get("/api/v1/gamification/achievements", headers=headers)).json()
    assert len(locked["items"]) == len(SEED_ACHIEVEMENTS)
    assert locked["unlocked_count"] == 0
    assert all(item["unlocked"] is False for item in locked["items"])
    assert all(item["progress_hint"] for item in locked["items"])

    equip_before = await client.patch(
        "/api/v1/gamification/profile/title",
        headers=headers,
        json={"title": "Pattern Pioneer"},
    )
    assert equip_before.status_code == 403

    async with db_session_factory() as session:
        session.add(UserProblemStatus(
            user_id=user_id,
            problem_id=problem_id,
            status=ProblemStatus.SOLVED,
            attempts_count=1,
        ))
        await session.commit()

    unlocked = (await client.get("/api/v1/gamification/achievements", headers=headers)).json()
    by_slug = {item["slug"]: item for item in unlocked["items"]}
    assert unlocked["unlocked_count"] == 2
    assert by_slug["first-solve"]["unlocked"] is True
    assert by_slug["pattern-pioneer"]["unlocked"] is True
    assert by_slug["ten-solver"]["unlocked"] is False
    assert by_slug["first-solve"]["unlocked_at"] is not None

    async with db_session_factory() as session:
        user_row = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        assert user_row.xp >= 50 + 75
        count = len((await session.execute(
            select(UserAchievement).where(UserAchievement.user_id == user_id)
        )).scalars().all())
        assert count == 2

    again = (await client.get("/api/v1/gamification/achievements", headers=headers)).json()
    assert again["unlocked_count"] == 2

    async with db_session_factory() as session:
        user_row = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        assert user_row.xp == 125  # no double-credit on idempotent re-evaluation

    equip = await client.patch(
        "/api/v1/gamification/profile/title",
        headers=headers,
        json={"title": "Pattern Pioneer"},
    )
    assert equip.status_code == 200
    assert equip.json()["active_title"] == "Pattern Pioneer"

    async with db_session_factory() as session:
        user_row = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        assert user_row.active_title == "Pattern Pioneer"

    equip_unknown = await client.patch(
        "/api/v1/gamification/profile/title",
        headers=headers,
        json={"title": "World Champion"},
    )
    assert equip_unknown.status_code == 403


async def test_mentor_panel_guards_and_detail(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    student_id, student_headers = await _register_and_headers(
        client, "ment-s@test.dev", "ment_student"
    )
    mentor_id, mentor_headers = await _register_and_headers(
        client, "ment-m@test.dev", "ment_mentor"
    )
    problem_id = await _seed_problem(db_session_factory, slug="ment-problem")

    blocked = await client.get("/api/v1/mentor/students", headers=student_headers)
    assert blocked.status_code == 403

    async with db_session_factory() as session:
        mentor = (await session.execute(select(User).where(User.id == mentor_id))).scalar_one()
        mentor.role = UserRole.MENTOR
        await session.commit()

    listing = await client.get("/api/v1/mentor/students", headers=mentor_headers)
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert any(item["id"] == student_id for item in items)
    target = next(item for item in items if item["id"] == student_id)
    assert target["xp"] == 0
    assert target["weak_patterns"] == []
    assert target["interview_readiness"] == 0.0

    detail = await client.get(f"/api/v1/mentor/students/{student_id}", headers=mentor_headers)
    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data["summary"]["id"] == student_id
    assert len(detail_data["logic_dna_traits"]) == 6
    assert detail_data["recent_replays"] == []

    missing = await client.get("/api/v1/mentor/students/999999", headers=mentor_headers)
    assert missing.status_code == 404


async def test_admin_panel_guards_crud_and_last_admin(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    student_id, student_headers = await _register_and_headers(
        client, "adm-s@test.dev", "adm_student"
    )
    mentor_id, mentor_headers = await _register_and_headers(
        client, "adm-m@test.dev", "adm_mentor"
    )
    admin_id, admin_headers = await _register_and_headers(
        client, "adm-a@test.dev", "adm_admin"
    )
    await _seed_problem(db_session_factory, slug="adm-problem")
    await _seed_achievements(db_session_factory)

    assert (
        await client.get("/api/v1/admin/overview", headers=student_headers)
    ).status_code == 403
    assert (
        await client.get("/api/v1/admin/overview", headers=mentor_headers)
    ).status_code == 403

    async with db_session_factory() as session:
        admin_row = (await session.execute(select(User).where(User.id == admin_id))).scalar_one()
        admin_row.role = UserRole.ADMIN
        await session.commit()

    overview = await client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    overview_data = overview.json()
    assert overview_data["total_users"] == 3
    assert overview_data["admins"] == 1
    assert overview_data["students"] >= 1
    assert overview_data["total_problems"] >= 1

    users_list = await client.get("/api/v1/admin/users", headers=admin_headers)
    assert users_list.status_code == 200
    assert len(users_list.json()["items"]) == 3

    searched = await client.get(
        "/api/v1/admin/users?search=adm-m", headers=admin_headers
    )
    assert len(searched.json()["items"]) == 1

    role_change = await client.patch(
        f"/api/v1/admin/users/{mentor_id}/role",
        headers=admin_headers,
        json={"role": "mentor"},
    )
    assert role_change.status_code == 200
    assert role_change.json()["role"] == "mentor"

    problem_create = await client.post(
        "/api/v1/admin/problems",
        headers=admin_headers,
        json={
            "slug": "admin-new-problem",
            "title": "Admin Created Problem",
            "difficulty": "medium",
            "pattern_category": "Graphs",
            "topic": "Graphs",
            "languages": ["python"],
            "description": "Created via admin panel.",
            "is_published": True,
        },
    )
    assert problem_create.status_code == 201, problem_create.text
    new_problem_id = problem_create.json()["id"]

    duplicate = await client.post(
        "/api/v1/admin/problems",
        headers=admin_headers,
        json={
            "slug": "admin-new-problem",
            "title": "Duplicate",
            "difficulty": "easy",
            "pattern_category": "Arrays",
            "topic": "Arrays",
            "languages": ["python"],
            "description": "dup",
            "is_published": False,
        },
    )
    assert duplicate.status_code == 409

    problem_update = await client.patch(
        f"/api/v1/admin/problems/{new_problem_id}",
        headers=admin_headers,
        json={"title": "Admin Renamed Problem"},
    )
    assert problem_update.status_code == 200
    assert problem_update.json()["title"] == "Admin Renamed Problem"

    achievement_create = await client.post(
        "/api/v1/admin/achievements",
        headers=admin_headers,
        json={
            "slug": "admin-made-achievement",
            "name": "Admin Achievement",
            "description": "Created via panel.",
            "category": "custom",
            "icon": "🛠️",
            "xp_reward": 10,
            "coin_reward": 5,
            "title_reward": None,
            "criteria_json": {"type": "problems_solved", "threshold": 3},
            "is_active": True,
        },
    )
    assert achievement_create.status_code == 201
    achievement_id = achievement_create.json()["id"]

    achievement_update = await client.patch(
        f"/api/v1/admin/achievements/{achievement_id}",
        headers=admin_headers,
        json={"description": "Updated description."},
    )
    assert achievement_update.status_code == 200

    problem_delete = await client.delete(
        f"/api/v1/admin/problems/{new_problem_id}", headers=admin_headers
    )
    assert problem_delete.status_code == 204
    assert (
        await client.delete(f"/api/v1/admin/problems/{new_problem_id}", headers=admin_headers)
    ).status_code == 404

    demote_self = await client.patch(
        f"/api/v1/admin/users/{admin_id}/role",
        headers=admin_headers,
        json={"role": "student"},
    )
    assert demote_self.status_code == 400


def test_seed_achievements_shape() -> None:
    assert 12 <= len(SEED_ACHIEVEMENTS) <= 15
    slugs = [str(a["slug"]) for a in SEED_ACHIEVEMENTS]
    assert len(slugs) == len(set(slugs))
    for achievement in SEED_ACHIEVEMENTS:
        assert achievement["criteria_json"].get("type")
        assert int(achievement["criteria_json"]["threshold"]) >= 1
        assert str(achievement["icon"]).strip()
        assert str(achievement["category"]).strip()
