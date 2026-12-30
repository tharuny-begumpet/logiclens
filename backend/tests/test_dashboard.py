"""Async integration tests for Module 3: Dashboard, AI Insight, Logic DNA & Analytics."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import settings
from app.core.constants import CORE_PATTERNS
from app.core.security import utc_now
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.daily_logic_progress import DailyLogicProgress
from app.models.enums import ProblemDifficulty, ProgrammingLanguage, ReplayStatus
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.problem import Problem
from app.models.user import User
from app.services import ai_insight_service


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
    ai_insight_service.clear_insight_cache()
    test_app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    test_app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


async def _register_and_headers(client: AsyncClient) -> tuple[int, dict[str, str]]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "dash@logiclens.dev",
            "username": "dash_user",
            "full_name": "Grace Hopper",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    payload = resp.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


async def test_dashboard_requires_auth(client: AsyncClient) -> None:
    for path in (
        "/api/v1/dashboard/summary",
        "/api/v1/dashboard/logic-dna",
        "/api/v1/dashboard/pattern-mastery",
        "/api/v1/dashboard/progress",
    ):
        assert (await client.get(path)).status_code == 401


async def test_brand_new_user_empty_states(client: AsyncClient) -> None:
    _, headers = await _register_and_headers(client)

    summary = await client.get("/api/v1/dashboard/summary", headers=headers)
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["is_new_user"] is True
    assert s_data["logic_score"] == 0.0
    assert s_data["xp"] == 0
    assert s_data["coins"] == 0
    assert s_data["current_streak"] == 0
    assert s_data["interview_readiness"] == 0.0
    assert s_data["daily_challenge"] is None
    assert s_data["strong_topics"] == []
    assert s_data["weak_topics"] == []
    assert s_data["recent_activity"] == []
    assert s_data["daily_ai_insight"]["source"] == "fallback"

    dna = await client.get("/api/v1/dashboard/logic-dna", headers=headers)
    assert dna.status_code == 200
    assert dna.json()["has_data"] is False
    assert len(dna.json()["traits"]) == 6
    assert len(dna.json()["pattern_profile"]) == 12

    mastery = await client.get("/api/v1/dashboard/pattern-mastery", headers=headers)
    assert mastery.status_code == 200
    m_data = mastery.json()
    assert m_data["total_patterns"] == 12
    assert m_data["has_data"] is False
    assert [p["pattern"] for p in m_data["patterns"]] == list(CORE_PATTERNS)

    progress = await client.get("/api/v1/dashboard/progress?range=7d", headers=headers)
    assert progress.status_code == 200
    assert progress.json()["has_data"] is False
    assert progress.json()["series"] == []


async def test_populated_dashboard_analytics_and_range_filtering(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)
    today = utc_now().date()

    async with db_session_factory() as session:
        user = (await session.execute(select(User).where(User.id == user_id))).scalar_one()
        user.xp = 1250
        user.coins = 340
        user.current_streak = 6
        user.longest_streak = 11
        user.last_active_date = today

        memory = (
            await session.execute(select(LearningMemory).where(LearningMemory.user_id == user_id))
        ).scalar_one()
        memory.strong_patterns = ["Arrays", "Strings"]
        memory.weak_patterns = ["Dynamic Programming", "Graphs"]
        memory.hint_dependency_score = 20.0

        dna = (
            await session.execute(select(LogicDNA).where(LogicDNA.user_id == user_id))
        ).scalar_one()
        dna.pattern_recognition_score = 84.0
        dna.decomposition_score = 78.0
        dna.edge_case_score = 72.0
        dna.complexity_intuition_score = 76.0
        dna.debugging_score = 80.0
        dna.consistency_score = 90.0
        dna.skill_vector = {
            "Arrays": 88,
            "Strings": 76,
            "Sliding Window": 62,
            "Dynamic Programming": 24,
            "Graphs": 18,
        }

        problem = Problem(
            slug="two-sum-window",
            title="Pair Target Window",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Sliding Window",
            description="Find a contiguous window matching a target sum.",
            constraints=[],
            examples=[],
            starter_templates={},
            is_published=True,
        )
        session.add(problem)
        await session.flush()

        session.add(
            LogicReplay(
                user_id=user_id,
                problem_id=problem.id,
                language=ProgrammingLanguage.PYTHON,
                stage_reached=3,
                selected_pattern="Sliding Window",
                events=[],
                status=ReplayStatus.COMPLETED,
            )
        )
        session.add(
            LogicJournal(
                user_id=user_id,
                problem_id=problem.id,
                title="Pointer invariant insight",
                entry_text="Shrinking the left pointer only when sum exceeds target keeps O(n).",
                key_takeaways=["Maintain monotonicity"],
                mistakes_noted=[],
                pattern_tags=["Sliding Window"],
                confidence_rating=4,
            )
        )

        # Progress points across 3d ago, 14d ago, and 45d ago
        for days_ago, score in ((45, 42.0), (14, 60.0), (3, 74.0), (0, 80.0)):
            session.add(
                DailyLogicProgress(
                    user_id=user_id,
                    progress_date=today - timedelta(days=days_ago),
                    logic_score=score,
                    confidence_score=score - 5.0,
                    thinking_speed_score=score - 2.0,
                    hint_dependency_score=max(10.0, 50.0 - score * 0.4),
                    interview_readiness=score - 3.0,
                    xp_earned=100,
                    coins_earned=25,
                    problems_attempted=2,
                    problems_completed=1,
                )
            )
        await session.commit()

    # Summary checks
    summary = (await client.get("/api/v1/dashboard/summary", headers=headers)).json()
    assert summary["is_new_user"] is False
    assert summary["logic_score"] == 80.0
    assert summary["xp"] == 1250
    assert summary["coins"] == 340
    assert summary["current_streak"] == 6
    assert summary["daily_challenge"]["title"] == "Pair Target Window"
    assert summary["strong_topics"] == ["Arrays", "Strings"]
    assert summary["weak_topics"] == ["Dynamic Programming", "Graphs"]
    assert len(summary["recent_activity"]) == 2
    assert {item["activity_type"] for item in summary["recent_activity"]} == {"replay", "journal"}

    # Logic DNA checks
    dna_data = (await client.get("/api/v1/dashboard/logic-dna", headers=headers)).json()
    assert dna_data["has_data"] is True
    assert "Arrays" in dna_data["coaching_message"]
    assert "Strings" in dna_data["coaching_message"]
    assert dna_data["pattern_profile"][0]["pattern"] == "Arrays"

    # Pattern mastery checks
    mastery = (await client.get("/api/v1/dashboard/pattern-mastery", headers=headers)).json()
    assert mastery["total_patterns"] == 12
    assert mastery["strongest_pattern"] == "Arrays"
    assert mastery["has_data"] is True

    # Range filtering checks
    p7 = (await client.get("/api/v1/dashboard/progress?range=7d", headers=headers)).json()
    p30 = (await client.get("/api/v1/dashboard/progress?range=30d", headers=headers)).json()
    p90 = (await client.get("/api/v1/dashboard/progress?range=90d", headers=headers)).json()
    assert len(p7["series"]) == 2
    assert p7["deltas"]["logic_score"] == 6.0
    assert len(p30["series"]) == 3
    assert len(p90["series"]) == 4
    assert p90["deltas"]["logic_score"] == 38.0

    # Invalid range rejected
    assert (await client.get("/api/v1/dashboard/progress?range=365d", headers=headers)).status_code == 422


async def test_ai_insight_uses_gemini_when_configured(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, headers = await _register_and_headers(client)
    monkeypatch.setattr(settings, "AI_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    async def _fake_gemini(_prompt: str) -> str:
        return (
            '```json\n'
            '{"message": "Great focus on invariants today.", '
            '"focus_pattern": "Sliding Window", '
            '"socratic_question": "When can you safely shrink the left edge?"}\n'
            '```'
        )

    monkeypatch.setattr(ai_insight_service, "_call_gemini", _fake_gemini)

    resp = await client.get("/api/v1/dashboard/summary", headers=headers)
    assert resp.status_code == 200
    insight = resp.json()["daily_ai_insight"]
    assert insight["source"] == "gemini"
    assert insight["focus_pattern"] == "Sliding Window"
    assert insight["socratic_question"] == "When can you safely shrink the left edge?"
