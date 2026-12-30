"""Async integration tests for Module 4: Problem Library, Roadmap, AI Recommendations & Revision."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from scripts.seed_problems import SEED_PROBLEMS
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.enums import (
    ProblemDifficulty,
    ProblemStatus,
    ProgrammingLanguage,
    ReplayStatus,
)
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.logic_replay import LogicReplay
from app.models.problem import Problem
from app.models.user import User
from app.models.user_problem_status import UserProblemStatus
from app.services import recommendation_service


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
    recommendation_service.clear_recommendation_cache()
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
            "email": "library@logiclens.dev",
            "username": "library_user",
            "full_name": "Ada Lovelace",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    payload = resp.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


def _make_problem(
    *,
    slug: str,
    title: str,
    difficulty: ProblemDifficulty,
    pattern_category: str,
    topic: str,
    languages: list[str],
    published: bool = True,
) -> Problem:
    return Problem(
        slug=slug,
        title=title,
        difficulty=difficulty,
        pattern_category=pattern_category,
        topic=topic,
        languages=languages,
        description=f"Description for {title}.",
        constraints=["1 <= n <= 10^5"],
        examples=[{"input": "n=1", "output": "1", "explanation": "Trivial"}],
        starter_templates={"python": "def solve():\n    pass\n"},
        expected_complexity={"time": "O(n)"},
        is_published=published,
    )


async def test_module4_requires_auth(client: AsyncClient) -> None:
    for path in (
        "/api/v1/problems",
        "/api/v1/roadmap",
        "/api/v1/recommendations",
        "/api/v1/revision",
    ):
        assert (await client.get(path)).status_code == 401


async def test_problem_list_filtering_search_and_pagination(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)

    problems = {
        "alpha-basics": _make_problem(
            slug="alpha-basics",
            title="Alpha Basics Warmup",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Basics",
            languages=["python", "java"],
        ),
        "beta-strings": _make_problem(
            slug="beta-strings",
            title="Beta String Reverse",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Strings",
            topic="Strings",
            languages=["python"],
        ),
        "gamma-graphs": _make_problem(
            slug="gamma-graphs",
            title="Gamma Graph Walk",
            difficulty=ProblemDifficulty.HARD,
            pattern_category="Graphs",
            topic="Graphs",
            languages=["java"],
        ),
        "delta-dp": _make_problem(
            slug="delta-dp",
            title="Delta Climbing Steps",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Dynamic Programming",
            topic="Dynamic Programming",
            languages=["python", "cpp"],
        ),
        "hidden-draft": _make_problem(
            slug="hidden-draft",
            title="Hidden Draft Problem",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Basics",
            languages=["python"],
            published=False,
        ),
    }

    async with db_session_factory() as session:
        for problem in problems.values():
            session.add(problem)
        await session.flush()
        session.add(
            UserProblemStatus(
                user_id=user_id,
                problem_id=problems["delta-dp"].id,
                status=ProblemStatus.SOLVED,
            )
        )
        await session.commit()

    base = "/api/v1/problems"

    all_resp = await client.get(base, headers=headers)
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert all_data["total"] == 4
    assert all_data["has_data"] is True
    assert {item["slug"] for item in all_data["items"]} == {
        "alpha-basics",
        "beta-strings",
        "gamma-graphs",
        "delta-dp",
    }

    easy = (await client.get(f"{base}?difficulty=easy", headers=headers)).json()
    assert {item["slug"] for item in easy["items"]} == {"alpha-basics", "beta-strings"}

    strings_topic = (await client.get(f"{base}?topic=Strings", headers=headers)).json()
    assert [item["slug"] for item in strings_topic["items"]] == ["beta-strings"]

    pattern = (await client.get(f"{base}?pattern=Graphs", headers=headers)).json()
    assert [item["slug"] for item in pattern["items"]] == ["gamma-graphs"]

    java_lang = (await client.get(f"{base}?language=java", headers=headers)).json()
    assert {item["slug"] for item in java_lang["items"]} == {"alpha-basics", "gamma-graphs"}

    solved = (await client.get(f"{base}?status=solved", headers=headers)).json()
    assert [item["slug"] for item in solved["items"]] == ["delta-dp"]
    assert solved["items"][0]["status"] == "solved"

    unsolved = (await client.get(f"{base}?status=unsolved", headers=headers)).json()
    assert {item["slug"] for item in unsolved["items"]} == {
        "alpha-basics",
        "beta-strings",
        "gamma-graphs",
    }

    search = (await client.get(f"{base}?search=Climbing", headers=headers)).json()
    assert [item["slug"] for item in search["items"]] == ["delta-dp"]

    paged = (await client.get(f"{base}?page=2&page_size=3", headers=headers)).json()
    assert paged["page"] == 2
    assert paged["page_size"] == 3
    assert paged["total_pages"] == 2
    assert len(paged["items"]) == 1

    assert (
        await client.get(f"{base}?difficulty=impossible", headers=headers)
    ).status_code == 422
    assert (
        await client.get(f"{base}?status=finished", headers=headers)
    ).status_code == 422


async def test_problem_detail_hides_solution_and_summarizes_attempts(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)

    async with db_session_factory() as session:
        problem = _make_problem(
            slug="detail-target",
            title="Detail Target Problem",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Sliding Window",
            topic="Sliding Window",
            languages=["python"],
        )
        session.add(problem)
        await session.flush()
        session.add(
            UserProblemStatus(
                user_id=user_id,
                problem_id=problem.id,
                status=ProblemStatus.IN_PROGRESS,
            )
        )
        session.add(
            LogicReplay(
                user_id=user_id,
                problem_id=problem.id,
                language=ProgrammingLanguage.PYTHON,
                stage_reached=3,
                selected_pattern="Sliding Window",
                events=[],
                hints_used=2,
                duration_seconds=900,
                status=ReplayStatus.COMPLETED,
            )
        )
        await session.commit()
        problem_id = problem.id

        hidden = _make_problem(
            slug="unpublished-target",
            title="Unpublished Target",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Basics",
            languages=["python"],
            published=False,
        )
        session.add(hidden)
        await session.commit()

    detail = await client.get(f"/api/v1/problems/{problem_id}", headers=headers)
    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data["title"] == "Detail Target Problem"
    assert detail_data["status"] == "in_progress"
    assert detail_data["attempt_summary"]["attempts_count"] == 1
    assert detail_data["attempt_summary"]["hints_used_total"] == 2
    assert detail_data["attempt_summary"]["best_stage_reached"] == 3
    assert "starter_templates" not in detail_data
    assert "expected_complexity" not in detail_data
    assert "solution" not in detail_data

    assert (await client.get("/api/v1/problems/999999", headers=headers)).status_code == 404


async def test_roadmap_progressive_unlock_and_completion(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)

    async with db_session_factory() as session:
        dna = (
            await session.execute(select(LogicDNA).where(LogicDNA.user_id == user_id))
        ).scalar_one()
        dna.skill_vector = {"Arrays": 85.0}

        basics_problem = _make_problem(
            slug="roadmap-basics",
            title="Roadmap Basics Problem",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Basics",
            languages=["python"],
        )
        loops_problem = _make_problem(
            slug="roadmap-loops",
            title="Roadmap Loops Problem",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic="Loops",
            languages=["python"],
        )
        functions_problem = _make_problem(
            slug="roadmap-functions",
            title="Roadmap Functions Problem",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Recursion",
            topic="Functions",
            languages=["python"],
        )
        trees_problem = _make_problem(
            slug="roadmap-trees",
            title="Roadmap Trees Problem",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Trees",
            topic="Trees",
            languages=["python"],
        )
        for problem in (basics_problem, loops_problem, functions_problem, trees_problem):
            session.add(problem)
        await session.commit()

    roadmap_url = "/api/v1/roadmap"
    first = (await client.get(roadmap_url, headers=headers)).json()
    states = {node["topic"]: node["state"] for node in first["nodes"]}
    assert len(first["nodes"]) == 10
    assert states["Basics"] == "completed"
    assert states["Loops"] == "completed"
    assert states["Functions"] == "unlocked"
    assert states["Strings"] == "locked"
    assert states["Sliding Window"] == "unlocked"
    assert states["Trees"] == "locked"
    assert states["Dynamic Programming"] == "locked"
    assert first["completed_count"] == 4
    assert first["has_data"] is True
    assert first["current_topic"] == "Functions"
    functions_node = next(node for node in first["nodes"] if node["topic"] == "Functions")
    assert [item["slug"] for item in functions_node["problems"]] == ["roadmap-functions"]

    async with db_session_factory() as session:
        problem_row = (
            await session.execute(select(Problem).where(Problem.slug == "roadmap-functions"))
        ).scalar_one()
        session.add(
            UserProblemStatus(
                user_id=user_id,
                problem_id=problem_row.id,
                status=ProblemStatus.SOLVED,
            )
        )
        await session.commit()

    second = (await client.get(roadmap_url, headers=headers)).json()
    states_after = {node["topic"]: node["state"] for node in second["nodes"]}
    assert states_after["Functions"] == "completed"
    assert states_after["Strings"] == "unlocked"
    assert second["completed_count"] == 5


async def test_recommendations_fallback_and_gemini(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id, headers = await _register_and_headers(client)

    empty = (await client.get("/api/v1/recommendations", headers=headers)).json()
    assert empty["source"] == "fallback"
    assert empty["next_problem"] is None
    assert empty["next_topic"] == "Basics"
    assert empty["recommended_difficulty"] == "easy"
    assert empty["mock_interview_prompt"]

    async with db_session_factory() as session:
        session.add(
            _make_problem(
                slug="rec-basics",
                title="Recommendation Basics Problem",
                difficulty=ProblemDifficulty.EASY,
                pattern_category="Arrays",
                topic="Basics",
                languages=["python"],
            )
        )
        await session.commit()

    recommendation_service.clear_recommendation_cache()
    fallback = (await client.get("/api/v1/recommendations", headers=headers)).json()
    assert fallback["source"] == "fallback"
    assert fallback["next_problem"]["slug"] == "rec-basics"
    assert fallback["next_problem"]["difficulty"] == "easy"
    assert fallback["next_topic"] == "Basics"
    assert fallback["next_pattern"] == "Arrays"

    monkeypatch.setattr(settings, "AI_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    async def _fake_gemini(_prompt: str) -> str:
        return (
            '```json\n'
            '{"next_problem": "Recommendation Basics Problem", '
            '"next_topic": "Basics", '
            '"next_pattern": "Arrays", '
            '"recommended_difficulty": "medium", '
            '"mock_interview_prompt": "Explain the invariant before coding.", '
            '"reason": "Strengthen foundation patterns first."}\n'
            '```'
        )

    monkeypatch.setattr(recommendation_service, "_call_gemini", _fake_gemini)
    recommendation_service.clear_recommendation_cache()

    gemini = (await client.get("/api/v1/recommendations", headers=headers)).json()
    assert gemini["source"] == "gemini"
    assert gemini["next_problem"]["slug"] == "rec-basics"
    assert gemini["recommended_difficulty"] == "medium"
    assert gemini["mock_interview_prompt"] == "Explain the invariant before coding."


async def test_revision_queue_flags_deduped_reasons(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)

    clean = (await client.get("/api/v1/revision", headers=headers)).json()
    assert clean["has_data"] is False
    assert clean["items"] == []

    async with db_session_factory() as session:
        memory = (
            await session.execute(select(LearningMemory).where(LearningMemory.user_id == user_id))
        ).scalar_one()
        memory.weak_patterns = ["Graphs"]

        flagged = _make_problem(
            slug="revision-flagged",
            title="Revision Flagged Problem",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Arrays",
            topic="Arrays",
            languages=["python"],
        )
        graph_problem = _make_problem(
            slug="revision-graphs",
            title="Revision Graph Problem",
            difficulty=ProblemDifficulty.HARD,
            pattern_category="Graphs",
            topic="Graphs",
            languages=["python"],
        )
        healthy = _make_problem(
            slug="revision-healthy",
            title="Revision Healthy Problem",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Strings",
            topic="Strings",
            languages=["python"],
        )
        for problem in (flagged, graph_problem, healthy):
            session.add(problem)
        await session.flush()

        session.add(
            LogicReplay(
                user_id=user_id,
                problem_id=flagged.id,
                language=ProgrammingLanguage.PYTHON,
                stage_reached=2,
                selected_pattern="Arrays",
                events=[],
                hints_used=4,
                duration_seconds=2400,
                status=ReplayStatus.ABANDONED,
            )
        )
        session.add(
            LogicReplay(
                user_id=user_id,
                problem_id=healthy.id,
                language=ProgrammingLanguage.PYTHON,
                stage_reached=3,
                selected_pattern="Strings",
                events=[],
                hints_used=0,
                duration_seconds=300,
                status=ReplayStatus.COMPLETED,
            )
        )
        session.add(
            UserProblemStatus(
                user_id=user_id,
                problem_id=healthy.id,
                status=ProblemStatus.SOLVED,
            )
        )
        await session.commit()

    queue = (await client.get("/api/v1/revision", headers=headers)).json()
    assert queue["has_data"] is True
    items = {item["slug"]: item for item in queue["items"]}
    assert set(items) == {"revision-flagged", "revision-graphs"}

    flagged_item = items["revision-flagged"]
    assert set(flagged_item["reasons"]) == {
        "high_hint_usage",
        "incorrect_attempts",
        "slow_thinking",
    }
    assert len(flagged_item["reasons"]) == len(set(flagged_item["reasons"]))

    graph_item = items["revision-graphs"]
    assert graph_item["reasons"] == ["weak_topic"]
    assert graph_item["status"] == "unsolved"

    assert queue["items"][0]["slug"] == "revision-flagged"


def test_seed_script_data_shape() -> None:
    assert 30 <= len(SEED_PROBLEMS) <= 60
    slugs = [str(item["slug"]) for item in SEED_PROBLEMS]
    assert len(slugs) == len(set(slugs))
    assert len({str(item["topic"]) for item in SEED_PROBLEMS}) >= 3
    assert {str(item["difficulty"].value) for item in SEED_PROBLEMS} >= {
        "beginner", "medium", "hard",
    }
    for item in SEED_PROBLEMS:
        assert str(item["topic"]).strip()
        assert isinstance(item["languages"], list) and item["languages"]
        assert str(item["pattern_category"]).strip()
        assert isinstance(item["starter_templates"], dict) and item["starter_templates"]
