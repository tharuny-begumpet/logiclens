"""Async integration tests for the beginner learning experience redesign."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from scripts.seed_problems import SEED_PROBLEMS
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import settings
from app.core.constants import BEGINNER_TOPICS, CORE_PATTERNS
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.enums import ProblemDifficulty
from app.models.problem import Problem
from app.models.problem import Problem
from app.models.workspace_session import WorkspaceSession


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


async def _register_and_headers(client: AsyncClient, email: str, username: str):
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Beginner Tester",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


async def _seed_problem(
    db_session_factory: async_sessionmaker[AsyncSession],
    *,
    topic: str,
    slug: str = "beginner-target",
    test_output: str = "5",
) -> int:
    async with db_session_factory() as session:
        problem = Problem(
            slug=slug,
            title=f"Beginner Problem {slug}",
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Arrays",
            topic=topic,
            languages=["python"],
            description="Read numbers and print the aggregated result.",
            constraints=["Values fit in standard integer ranges."],
            examples=[{"input": "2 3", "output": "5", "explanation": "Sum"}],
            starter_templates={"python": f"print('{test_output}')\n"},
            test_cases=[
                {"input": "2 3", "expected_output": test_output},
                {"input": "-4 9", "expected_output": test_output},
            ],
            is_published=True,
        )
        session.add(problem)
        await session.commit()
        return problem.id


_UNDERSTAND_PAYLOAD = {
    "input_desc": "The input is a list of integers read from standard input.",
    "output_desc": "The output is a single integer printed to standard output.",
    "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
    "objective_desc": "Aggregate the values correctly in a single traversal.",
}


def test_beginner_seed_catalog_shape() -> None:
    beginner = [p for p in SEED_PROBLEMS if str(p["topic"]) in BEGINNER_TOPICS]
    advanced = [p for p in SEED_PROBLEMS if str(p["topic"]) not in BEGINNER_TOPICS]

    assert len(beginner) >= 27
    assert {str(p["topic"]) for p in beginner} == set(BEGINNER_TOPICS)
    for payload in beginner:
        assert payload["difficulty"] is ProblemDifficulty.BEGINNER
        assert str(payload["pattern_category"]) in CORE_PATTERNS
        assert len(payload["test_cases"]) >= 2  # type: ignore[arg-type]
        assert str(payload.get("solution_code") or "").strip()
        assert payload["tags"]

    assert len(advanced) >= 9
    for payload in advanced:
        assert payload["difficulty"] in (ProblemDifficulty.MEDIUM, ProblemDifficulty.HARD)
        assert str(payload["topic"]) not in BEGINNER_TOPICS


async def test_understand_and_hint_require_auth(client: AsyncClient) -> None:
    for method, path, body in (
        ("POST", "/api/v1/workspace/problems/1/understand", _UNDERSTAND_PAYLOAD),
        ("POST", "/api/v1/workspace/problems/1/hint", {"stage": 1}),
    ):
        resp = await client.request(method, path, json=body)
        assert resp.status_code == 401, (path, resp.status_code)


async def test_understand_gate_gentle_pass_and_stage1_ordering(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "beg1@test.dev", "beg_user1")
    problem_id = await _seed_problem(db_session_factory, topic="Variables and Input/Output")

    premature_stage1 = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={"pattern": "Arrays", "data_structure": "Array", "approach": "Single pass"},
    )
    assert premature_stage1.status_code == 400

    thin = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json={
            "input_desc": "numbers",
            "output_desc": "a number",
            "constraints_desc": "small",
            "objective_desc": "sum them",
        },
    )
    assert thin.status_code == 200
    thin_data = thin.json()
    assert thin_data["passed"] is False
    assert thin_data["correction"] is not None
    assert thin_data["correction"]["what_wrong"]
    assert thin_data["correction"]["how_to_correct"]

    passed = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json=_UNDERSTAND_PAYLOAD,
    )
    assert passed.status_code == 200
    assert passed.json()["passed"] is True
    assert passed.json()["source"] == "fallback"

    session_data = (
        await client.get(f"/api/v1/workspace/problems/{problem_id}/session", headers=headers)
    ).json()
    assert session_data["understand_passed"] is True
    assert session_data["current_stage"] == 2

    stage1_now = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={"pattern": "Arrays", "data_structure": "Array", "approach": "Single pass"},
    )
    assert stage1_now.status_code == 200

    async with db_session_factory() as session:
        row = (
            await session.execute(
                select(WorkspaceSession).where(WorkspaceSession.problem_id == problem_id)
            )
        ).scalar_one()
        assert row.understand_passed is True
        assert set(row.understand_json) == {
            "input_desc", "output_desc", "constraints_desc", "objective_desc",
        }


async def test_progressive_hints_without_token_exhaustion(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "beg2@test.dev", "beg_user2")
    problem_id = await _seed_problem(db_session_factory, topic="Loops", slug="hint-target")

    levels = []
    for _ in range(4):
        resp = await client.post(
            f"/api/v1/workspace/problems/{problem_id}/hint",
            headers=headers,
            json={"stage": 2},
        )
        assert resp.status_code == 200
        body = resp.json()
        levels.append(body["level"])
        assert body["clue"]
        assert "def " not in body["clue"]
    assert levels == [1, 2, 3, 4]

    hints_count = (
        await client.post(
            f"/api/v1/workspace/problems/{problem_id}/hint",
            headers=headers,
            json={"stage": 2},
        )
    ).json()
    assert hints_count["hints_used"] == 5

    async with db_session_factory() as session:
        row = (
            await session.execute(
                select(WorkspaceSession).where(WorkspaceSession.problem_id == problem_id)
            )
        ).scalar_one()
        assert row.hints_used == 5
        stage2_hints = [h for h in row.hints_used_json if h.get("stage") == 2]
        assert [h["level"] for h in stage2_hints] == [1, 2, 3, 4, 5]


async def test_failed_gates_carry_correction_feedback(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "beg3@test.dev", "beg_user3")
    problem_id = await _seed_problem(db_session_factory, topic="Strings", slug="correction-target")

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand", headers=headers, json=_UNDERSTAND_PAYLOAD
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={"pattern": "Strings", "data_structure": "String", "approach": "Two-pointer scan"},
    )

    thin_explain = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={"explanation_text": "Just loop over the input and return something."},
    )
    assert thin_explain.status_code == 200
    explain_data = thin_explain.json()
    assert explain_data["passed"] is False
    assert explain_data["correction"] is not None
    assert explain_data["correction"]["how_to_correct"]

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Strings pattern with a two-pointer scan, loop once over the input, "
                "and cover the empty input edge case and a single element boundary in traversal order."
            )
        },
    )
    bad_stage2 = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage2",
        headers=headers,
        json={
            "algorithm_steps": [],
            "pseudocode": "too short",
            "time_complexity": "O(n^2)",
            "space_complexity": "O(n)",
        },
    )
    assert bad_stage2.status_code == 200
    stage2_data = bad_stage2.json()
    assert stage2_data["valid"] is False
    assert stage2_data["issues"]
    assert stage2_data["correction"] is not None
    assert stage2_data["correction"]["what_wrong"]


async def test_beginner_arithmetic_explain_passes_without_traversal_language(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Beginner arithmetic must pass Explain without traversal/edge phrasing."""
    _, headers = await _register_and_headers(client, "beg5@test.dev", "beg_user5")

    async with db_session_factory() as session:
        problem = Problem(
            slug="arithmetic-explain-target",
            title="Sum Two Provided Integers",
            difficulty=ProblemDifficulty.BEGINNER,
            pattern_category="Arrays",
            topic="Basic Math Problems",
            languages=["python"],
            description="Read two integers and print their sum.",
            constraints=["Values fit standard ranges."],
            examples=[{"input": "2 3", "output": "5", "explanation": "Sum"}],
            starter_templates={"python": "print('5')\n"},
            solution_code="print('5')\n",
            tags=["beginner", "math"],
            test_cases=[
                {"input": "2 3", "expected_output": "5"},
                {"input": "-4 9", "expected_output": "5"},
            ],
            is_published=True,
        )
        session.add(problem)
        await session.commit()
        problem_id = problem.id

    workspace = f"/api/v1/workspace/problems/{problem_id}"
    await client.post(f"{workspace}/understand", headers=headers, json=_UNDERSTAND_PAYLOAD)
    await client.post(
        f"{workspace}/stage1",
        headers=headers,
        json={"pattern": "Arrays", "data_structure": "Array", "approach": "Read and add"},
    )

    plain = await client.post(
        f"{workspace}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I read the two integers from input, add them together because the objective "
                "asks for their sum, and print the result."
            )
        },
    )
    assert plain.status_code == 200
    plain_data = plain.json()
    assert plain_data["passed"] is True, plain_data

    session_after = (
        await client.get(f"/api/v1/workspace/problems/{problem_id}/session", headers=headers)
    ).json()
    assert session_after["stage2_unlocked"] is True
    assert session_after["current_stage"] == 3


async def test_submit_returns_learning_oriented_feedback(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest_asyncio,
) -> None:
    _, headers = await _register_and_headers(client, "beg4@test.dev", "beg_user4")
    problem_id = await _seed_problem(
        db_session_factory, topic="Dictionaries", slug="feedback-target", test_output="5"
    )
    monkeypatch.setattr(settings, "EXEC_PROVIDER", "sandbox")

    workspace = f"/api/v1/workspace/problems/{problem_id}"
    await client.post(f"{workspace}/understand", headers=headers, json=_UNDERSTAND_PAYLOAD)
    await client.post(
        f"{workspace}/stage1",
        headers=headers,
        json={"pattern": "Arrays", "data_structure": "Hash Map", "approach": "Frequency counting"},
    )
    await client.post(
        f"{workspace}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Hash Maps pattern with a frequency map, loop once over the input, "
                "and cover the empty input edge case and a single element boundary in traversal order."
            )
        },
    )
    await client.post(
        f"{workspace}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies"],
            "pseudocode": "for each value: count it in the map",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    )

    accepted = await client.post(
        f"{workspace}/submit", headers=headers, json={"code": "print('5')"}
    )
    assert accepted.status_code == 200
    payload = accepted.json()
    assert payload["difficulty_rating"] == "Beginner"
    assert payload["strengths"]
    assert payload["suggestions"]
    assert payload["concepts_to_revise"]
    assert "Arrays" in payload["concepts_to_revise"]

    failed = await client.post(
        f"{workspace}/submit", headers=headers, json={"code": "print('wrong')"}
    )
    assert failed.status_code == 200
    failed_payload = failed.json()
    assert failed_payload["mistakes"]
    assert failed_payload["difficulty_rating"] == "Beginner"
