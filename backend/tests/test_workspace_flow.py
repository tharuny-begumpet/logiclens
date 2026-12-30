"""Async integration tests for Module 5: 3-Stage Workspace & AI Learning Personas."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from scripts.seed_problems import SEED_PROBLEMS
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.enums import ProblemDifficulty
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.problem import Problem
from app.models.user_problem_status import UserProblemStatus
from app.models.workspace_session import WorkspaceSession
from app.services import persona_service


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


async def _register_and_headers(client: AsyncClient) -> tuple[int, dict[str, str]]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "workspace@logiclens.dev",
            "username": "workspace_user",
            "full_name": "Alan Turing",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    payload = resp.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


async def _seed_problem(
    db_session_factory: async_sessionmaker[AsyncSession],
    *,
    slug: str = "workspace-target",
) -> int:
    async with db_session_factory() as session:
        problem = Problem(
            slug=slug,
            title="Workspace Target Problem",
            difficulty=ProblemDifficulty.MEDIUM,
            pattern_category="Arrays",
            topic="Arrays",
            languages=["python"],
            description="Aggregate values with a frequency map and sliding window.",
            constraints=["1 <= n <= 10^5"],
            examples=[{"input": "n=3", "output": "3", "explanation": "Trivial"}],
            starter_templates={"python": "print('5')\n"},
            test_cases=[
                {"input": "2 3", "expected_output": "5"},
                {"input": "-4 9", "expected_output": "5"},
            ],
            is_published=True,
        )
        session.add(problem)
        await session.commit()
        return problem.id


async def test_workspace_requires_auth(client: AsyncClient) -> None:
    problem_id = 1
    paths = [
        ("GET", f"/api/v1/workspace/problems/{problem_id}/session", None),
        ("PATCH", f"/api/v1/workspace/problems/{problem_id}/persona", {"persona": "teacher"}),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/understand", {
            "input_desc": "int", "output_desc": "int", "constraints_desc": "small", "objective_desc": "sum",
        }),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/hint", {"stage": 1}),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/stage1", {
            "pattern": "Arrays",
            "data_structure": "Array",
            "approach": "Frequency scan",
        }),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/explain", {
            "explanation_text": "We scan once and track counts.",
        }),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/stage2", {
            "algorithm_steps": ["Initialize counts"],
            "pseudocode": "for each element: count it",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        }),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/coach", {"message": "I am stuck."}),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/run", {"code": "print('5')"}),
        ("POST", f"/api/v1/workspace/problems/{problem_id}/submit", {"code": "print('5')"}),
    ]
    for method, path, body in paths:
        response = await client.request(method, path, json=body)
        assert response.status_code == 401, (method, path, response.status_code)


async def test_session_bootstrap_idempotent_with_problem_card(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)

    unknown = await client.get("/api/v1/workspace/problems/999999/session", headers=headers)
    assert unknown.status_code == 404

    first = await client.get(f"/api/v1/workspace/problems/{problem_id}/session", headers=headers)
    assert first.status_code == 200
    payload = first.json()
    assert payload["current_stage"] == 1
    assert payload["explain_unlocked"] is False
    assert payload["stage2_unlocked"] is False
    assert payload["stage3_unlocked"] is False
    assert payload["persona"] == "socratic"
    assert payload["language"] == "python"
    assert payload["status"] == "in_progress"
    assert payload["problem"]["title"] == "Workspace Target Problem"
    assert payload["problem"]["starter_template"] == "print('5')\n"
    assert len(payload["problem"]["test_cases"]) == 2

    second = await client.get(f"/api/v1/workspace/problems/{problem_id}/session", headers=headers)
    assert second.status_code == 200

    async with db_session_factory() as session:
        count = await session.execute(
            select(func.count(WorkspaceSession.id)).where(
                WorkspaceSession.problem_id == problem_id
            )
        )
        assert int(count.scalar_one()) == 1


async def test_stage1_submits_and_returns_socratic_feedback(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json={
            "input_desc": "The input is a list of integers read from standard input.",
            "output_desc": "The output is a single integer printed to standard output.",
            "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
            "objective_desc": "Aggregate the values correctly in a single traversal.",
        },
    )

    resp = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={
            "pattern": "arrays",
            "data_structure": "Hash Map",
            "approach": "Single frequency pass",
        },
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["source"] == "fallback"
    assert payload["persona"] == "socratic"
    assert payload["message"]
    assert payload["question"]
    assert "def " not in payload["message"] + payload["question"]

    async with db_session_factory() as session:
        row = (
            await session.execute(select(WorkspaceSession).where(WorkspaceSession.problem_id == problem_id))
        ).scalar_one()
        assert row.pattern_choice == "Arrays"
        assert row.data_structure_choice == "Hash Map"
        assert row.stage1_unlocked_explain is True


async def test_explain_gate_blocks_then_unlocks_stage2(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)

    gated_problem_id = await _seed_problem(db_session_factory, slug="gate-check")
    early = await client.post(
        f"/api/v1/workspace/problems/{gated_problem_id}/explain",
        headers=headers,
        json={"explanation_text": "We could maybe look at the numbers and add them."},
    )
    assert early.status_code == 400

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json={
            "input_desc": "The input is a list of integers read from standard input.",
            "output_desc": "The output is a single integer printed to standard output.",
            "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
            "objective_desc": "Aggregate the values correctly in a single traversal.",
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={
            "pattern": "Arrays",
            "data_structure": "Hash Map",
            "approach": "Frequency pass",
        },
    )

    thin = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={"explanation_text": "Just loop over the input and return something."},
    )
    assert thin.status_code == 200
    thin_payload = thin.json()
    assert thin_payload["passed"] is False
    assert thin_payload["source"] == "fallback"

    rich = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Arrays pattern with a hash map to count frequencies. I loop once over "
                "the input, update counts, and handle the empty input edge case plus a single "
                "element boundary before returning the aggregated traversal result."
            )
        },
    )
    assert rich.status_code == 200
    rich_payload = rich.json()
    assert rich_payload["passed"] is True
    assert rich_payload["logic_quality"] > 0
    assert rich_payload["feedback"]

    session_resp = await client.get(
        f"/api/v1/workspace/problems/{problem_id}/session", headers=headers
    )
    session_data = session_resp.json()
    assert session_data["understand_passed"] is True
    assert session_data["stage2_unlocked"] is True
    assert session_data["current_stage"] == 3
    assert session_data["current_stage"] == 3
    assert session_data["explanation_text"].startswith("I use the Arrays pattern")


async def test_stage2_validates_and_unlocks_coding(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)

    blocked = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies"],
            "pseudocode": "loop and count",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    )
    assert blocked.status_code == 400

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json={
            "input_desc": "The input is a list of integers read from standard input.",
            "output_desc": "The output is a single integer printed to standard output.",
            "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
            "objective_desc": "Aggregate the values correctly in a single traversal.",
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={
            "pattern": "Arrays",
            "data_structure": "Hash Map",
            "approach": "Frequency pass",
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Arrays pattern with a hash map, loop once over the input, and cover the "
                "empty input edge case and a single element boundary in traversal order."
            )
        },
    )

    invalid = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies"],
            "pseudocode": "loop and count",
            "time_complexity": "O(n!)",
            "space_complexity": "O(n)",
        },
    )
    assert invalid.status_code == 422

    valid = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies", "Aggregate maximum"],
            "pseudocode": "for each value:\n  increment count\nreturn aggregate",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    )
    assert valid.status_code == 200
    assert valid.json()["valid"] is True

    session_data = (
        await client.get(f"/api/v1/workspace/problems/{problem_id}/session", headers=headers)
    ).json()
    assert session_data["stage3_unlocked"] is True
    assert session_data["current_stage"] == 4
    assert session_data["algorithm_steps"] == ["Count frequencies", "Aggregate maximum"]
    assert session_data["time_complexity"] == "O(n)"
    assert session_data["space_complexity"] == "O(n)"


async def test_coach_turns_persona_switch_and_gemini_reply(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)

    first = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/coach",
        headers=headers,
        json={"message": "Where do I start?"},
    )
    assert first.status_code == 200
    first_payload = first.json()
    assert first_payload["source"] == "fallback"
    assert first_payload["hints_used"] == 1
    assert "def " not in first_payload["reply"]

    second = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/coach",
        headers=headers,
        json={"message": "Still unsure about the boundary.", "persona": "game_master"},
    )
    assert second.json()["hints_used"] == 2

    patched = await client.patch(
        f"/api/v1/workspace/problems/{problem_id}/persona",
        headers=headers,
        json={"persona": "game_master"},
    )
    assert patched.status_code == 200
    assert patched.json()["persona"] == "game_master"

    monkeypatch.setattr(settings, "AI_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    async def _fake_gemini(_system: str, _prompt: str) -> str:
        return '{"reply": "Which invariant keeps your traversal correct at each step?"}'

    monkeypatch.setattr(persona_service, "_call_gemini", _fake_gemini)

    gemini = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/coach",
        headers=headers,
        json={"message": "Any nudge?"},
    )
    gemini_payload = gemini.json()
    assert gemini_payload["source"] == "gemini"
    assert gemini_payload["reply"].startswith("Which invariant")
    assert gemini_payload["hints_used"] == 3


async def test_run_and_submit_with_sandbox_execution_and_review(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id, headers = await _register_and_headers(client)
    problem_id = await _seed_problem(db_session_factory)
    monkeypatch.setattr(settings, "EXEC_PROVIDER", "sandbox")

    # Stage gate removed — Run and Submit now work from any stage.
    # The premature run should SUCCEED and return execution results.
    premature_run = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/run",
        headers=headers,
        json={"code": "print('5')"},
    )
    assert premature_run.status_code == 200

    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/understand",
        headers=headers,
        json={
            "input_desc": "The input is a list of integers read from standard input.",
            "output_desc": "The output is a single integer printed to standard output.",
            "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
            "objective_desc": "Aggregate the values correctly in a single traversal.",
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage1",
        headers=headers,
        json={
            "pattern": "Arrays",
            "data_structure": "Hash Map",
            "approach": "Frequency pass",
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Arrays pattern with a hash map, loop once over the input, and cover the "
                "empty input edge case and a single element boundary during traversal."
            )
        },
    )
    await client.post(
        f"/api/v1/workspace/problems/{problem_id}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies"],
            "pseudocode": "for each value: count it",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    )

    run = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/run",
        headers=headers,
        json={"code": "print('5')"},
    )
    assert run.status_code == 200
    run_payload = run.json()
    assert run_payload["provider"] == "sandbox"
    assert run_payload["status"] == "accepted"
    assert run_payload["passed"] == run_payload["total"] == 2

    submit = await client.post(
        f"/api/v1/workspace/problems/{problem_id}/submit",
        headers=headers,
        json={"code": "print('5')"},
    )
    assert submit.status_code == 200
    submit_payload = submit.json()
    assert submit_payload["session_status"] == "completed"
    assert submit_payload["problem_status"] == "solved"
    assert submit_payload["execution"]["status"] == "accepted"
    review = submit_payload["review"]
    assert review["source"] == "fallback"
    for section in ("logic", "optimization", "edge_cases", "best_practices"):
        assert 0.0 <= review[section]["score"] <= 100.0
        assert review[section]["comment"]

    async with db_session_factory() as session:
        status_row = (
            await session.execute(
                select(UserProblemStatus).where(UserProblemStatus.problem_id == problem_id)
            )
        ).scalar_one()
        assert status_row.user_id == user_id
        assert status_row.status.value == "solved"
        assert status_row.attempts_count == 1

        dna = (
            await session.execute(select(LogicDNA).where(LogicDNA.user_id == user_id))
        ).scalar_one()
        assert dna.skill_vector.get("Arrays", 0) > 0
        assert dna.pattern_recognition_score > 0

        memory = (
            await session.execute(
                select(LearningMemory).where(LearningMemory.user_id == user_id)
            )
        ).scalar_one()
        assert "Arrays" in memory.strong_patterns

        workspace_row = (
            await session.execute(
                select(WorkspaceSession).where(WorkspaceSession.problem_id == problem_id)
            )
        ).scalar_one()
        assert workspace_row.status.value == "completed"
        assert workspace_row.last_code == "print('5')"


def test_seed_problems_include_test_cases() -> None:
    assert 30 <= len(SEED_PROBLEMS) <= 60
    for item in SEED_PROBLEMS:
        cases = item.get("test_cases")
        assert isinstance(cases, list) and len(cases) >= 2
        for case in cases:
            assert "input" in case and "expected_output" in case
