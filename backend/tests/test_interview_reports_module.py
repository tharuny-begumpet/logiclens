"""Async integration tests for Module 7: AI Mock Interview & Weekly AI Progress Report."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import date, timedelta

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.daily_logic_progress import DailyLogicProgress
from app.models.enums import ProblemDifficulty, ProblemStatus, ProgrammingLanguage
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.mock_interview_session import MockInterviewSession
from app.models.problem import Problem
from app.models.user import User
from app.models.user_problem_status import UserProblemStatus
from app.models.weekly_progress_report import WeeklyProgressReport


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
            "full_name": "Alan Kay",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def _make_problem(
    slug: str,
    pattern: str = "Arrays",
    difficulty: ProblemDifficulty = ProblemDifficulty.MEDIUM,
) -> Problem:
    return Problem(
        slug=slug,
        title=f"Problem {slug}",
        difficulty=difficulty,
        pattern_category=pattern,
        topic=pattern,
        languages=["python"],
        description="Solve it.",
        constraints=[],
        examples=[],
        starter_templates={"python": "pass"},
        test_cases=[{"input": "1", "expected_output": "1"}],
        is_published=True,
    )


async def test_module7_requires_auth(client: AsyncClient) -> None:
    paths = [
        ("POST", "/api/v1/interviews", {"persona": "interviewer"}),
        ("POST", "/api/v1/interviews/1/turn", {"response": "My initial approach here."}),
        ("POST", "/api/v1/interviews/1/finish", None),
        ("GET", "/api/v1/interviews", None),
        ("GET", "/api/v1/interviews/1", None),
        ("POST", "/api/v1/reports/weekly/generate", None),
        ("GET", "/api/v1/reports/weekly/latest", None),
        ("GET", "/api/v1/reports/weekly", None),
    ]
    for method, path, body in paths:
        resp = await client.request(method, path, json=body)
        assert resp.status_code == 401, (method, path, resp.status_code)


async def test_interview_start_no_problems_404(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "iv1@test.dev", "iv_user1")
    resp = await client.post("/api/v1/interviews", headers=headers, json={"persona": "interviewer"})
    assert resp.status_code == 404


async def test_interview_full_lifecycle(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "iv2@test.dev", "iv_user2")

    async with db_session_factory() as session:
        problem_weak = _make_problem("iv-arrays", "Arrays", ProblemDifficulty.EASY)
        problem_other = _make_problem("iv-graphs", "Graphs", ProblemDifficulty.HARD)
        session.add(problem_weak)
        session.add(problem_other)
        await session.flush()
        session.add(UserProblemStatus(
            user_id=user_id,
            problem_id=problem_other.id,
            status=ProblemStatus.SOLVED,
            attempts_count=1,
        ))
        memory = (
            await session.execute(select(LearningMemory).where(LearningMemory.user_id == user_id))
        ).scalar_one()
        memory.weak_patterns = ["Arrays"]
        await session.commit()

    start = await client.post(
        "/api/v1/interviews",
        headers=headers,
        json={"persona": "interviewer"},
    )
    assert start.status_code == 201, start.text
    start_data = start.json()
    session_id = start_data["summary"]["id"]
    assert start_data["summary"]["status"] == "in_progress"
    assert start_data["summary"]["problem_title"] == "Problem iv-arrays"
    assert len(start_data["transcript"]) == 1
    assert start_data["transcript"][0]["role"] == "interviewer"
    assert "def " not in start_data["transcript"][0]["text"]
    assert start_data["scorecard"] is None

    turn1 = await client.post(
        f"/api/v1/interviews/{session_id}/turn",
        headers=headers,
        json={"response": "I would use a hash map to track frequencies in a single pass."},
    )
    assert turn1.status_code == 200
    transcript_after = turn1.json()["transcript"]
    assert len(transcript_after) == 3
    assert transcript_after[1]["role"] == "student"
    assert transcript_after[2]["role"] == "interviewer"
    assert "def " not in transcript_after[2]["text"]

    turn2 = await client.post(
        f"/api/v1/interviews/{session_id}/turn",
        headers=headers,
        json={"response": "The edge case is an empty array; I return 0. Brute force is O(n^2), optimal is O(n)."},
    )
    assert turn2.status_code == 200
    assert len(turn2.json()["transcript"]) == 5

    completed_turn = await client.post(
        f"/api/v1/interviews/{session_id}/turn",
        headers=headers,
        json={"response": "This response should fail because we will finish first."},
    )
    assert completed_turn.status_code == 200

    finish = await client.post(f"/api/v1/interviews/{session_id}/finish", headers=headers)
    assert finish.status_code == 200, finish.text
    finish_data = finish.json()
    assert finish_data["summary"]["status"] == "completed"
    assert finish_data["summary"]["completed_at"] is not None
    assert finish_data["scorecard"] is not None
    scorecard = finish_data["scorecard"]
    for dim in ("communication", "logic", "algorithm_selection",
                "data_structures", "optimization", "confidence", "overall"):
        assert 0.0 <= scorecard[dim] <= 100.0, dim
    assert scorecard["strengths"]
    assert scorecard["improvements"]
    expected_overall = round(
        sum(scorecard[k] for k in ("communication", "logic", "algorithm_selection",
                                   "data_structures", "optimization", "confidence")) / 6,
        1,
    )
    assert abs(scorecard["overall"] - expected_overall) < 0.5
    assert finish_data["feedback_summary"]
    assert 0.0 <= finish_data["readiness_delta"] <= 100.0

    async with db_session_factory() as session:
        mem = (await session.execute(
            select(LearningMemory).where(LearningMemory.user_id == user_id)
        )).scalar_one()
        assert mem.interview_readiness > 0.0
        expected_readiness = round(0.6 * 0.0 + 0.4 * scorecard["overall"], 1)
        assert abs(mem.interview_readiness - expected_readiness) < 0.5

    finish_again = await client.post(f"/api/v1/interviews/{session_id}/finish", headers=headers)
    assert finish_again.status_code == 400

    turn_after = await client.post(
        f"/api/v1/interviews/{session_id}/turn",
        headers=headers,
        json={"response": "Trying to respond after the session is complete."},
    )
    assert turn_after.status_code == 400

    detail = await client.get(f"/api/v1/interviews/{session_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["summary"]["turns"] == 3

    listing = await client.get("/api/v1/interviews", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()["items"]) == 1
    assert listing.json()["items"][0]["overall_score"] is not None

    assert (await client.get("/api/v1/interviews/999999", headers=headers)).status_code == 404


async def test_interview_explicit_problem_and_difficulty_filter(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "iv3@test.dev", "iv_user3")

    async with db_session_factory() as session:
        easy = _make_problem("iv-easy", "Arrays", ProblemDifficulty.EASY)
        hard = _make_problem("iv-hard", "Arrays", ProblemDifficulty.HARD)
        session.add(easy)
        session.add(hard)
        await session.commit()
        easy_id = easy.id

    explicit = await client.post(
        "/api/v1/interviews",
        headers=headers,
        json={"problem_id": easy_id, "persona": "teacher"},
    )
    assert explicit.status_code == 201
    assert explicit.json()["summary"]["problem_title"] == "Problem iv-easy"
    assert explicit.json()["summary"]["persona"] == "teacher"

    hard_filter = await client.post(
        "/api/v1/interviews",
        headers=headers,
        json={"difficulty": "hard", "persona": "interviewer"},
    )
    assert hard_filter.status_code == 201
    assert hard_filter.json()["summary"]["problem_difficulty"] == "hard"


async def test_interview_finish_zero_turns_400(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "iv4@test.dev", "iv_user4")
    async with db_session_factory() as session:
        session.add(_make_problem("iv-zero-turns"))
        await session.commit()

    start = await client.post("/api/v1/interviews", headers=headers, json={"persona": "socratic"})
    assert start.status_code == 201
    session_id = start.json()["summary"]["id"]
    finish = await client.post(f"/api/v1/interviews/{session_id}/finish", headers=headers)
    assert finish.status_code == 400


async def test_weekly_report_generate_and_idempotent(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "rpt1@test.dev", "rpt_user1")

    empty = await client.post("/api/v1/reports/weekly/generate", headers=headers)
    assert empty.status_code == 200, empty.text
    rpt = empty.json()
    assert rpt["problems_solved"] == 0
    assert rpt["logic_score_delta"] == 0.0
    assert rpt["ai_summary"]
    assert rpt["source"] == "fallback"
    today = date.today()
    assert rpt["week_start"] == (today - timedelta(days=6)).isoformat()
    assert rpt["week_end"] == today.isoformat()

    async with db_session_factory() as session:
        count_before = len((await session.execute(
            select(WeeklyProgressReport).where(WeeklyProgressReport.user_id == user_id)
        )).scalars().all())
    assert count_before == 1

    regenerate = await client.post("/api/v1/reports/weekly/generate", headers=headers)
    assert regenerate.status_code == 200

    async with db_session_factory() as session:
        count_after = len((await session.execute(
            select(WeeklyProgressReport).where(WeeklyProgressReport.user_id == user_id)
        )).scalars().all())
    assert count_after == 1

    latest = await client.get("/api/v1/reports/weekly/latest", headers=headers)
    assert latest.status_code == 200
    assert latest.json()["id"] == rpt["id"]

    history = await client.get("/api/v1/reports/weekly", headers=headers)
    assert history.status_code == 200
    assert len(history.json()["items"]) == 1
    assert history.json()["has_data"] is True


async def test_weekly_report_with_activity_data(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "rpt2@test.dev", "rpt_user2")
    today = date.today()
    week_start = today - timedelta(days=6)
    mid_week = today - timedelta(days=3)

    async with db_session_factory() as session:
        problem = _make_problem("rpt-arrays", "Arrays")
        session.add(problem)
        await session.flush()

        session.add(UserProblemStatus(
            user_id=user_id,
            problem_id=problem.id,
            status=ProblemStatus.SOLVED,
            attempts_count=1,
        ))
        session.add(LogicReplay(
            user_id=user_id,
            problem_id=problem.id,
            language=ProgrammingLanguage.PYTHON,
            stage_reached=3,
            events=[],
            status=__import__("app.models.enums", fromlist=["ReplayStatus"]).ReplayStatus.COMPLETED,
        ))
        session.add(LogicJournal(
            user_id=user_id,
            problem_id=problem.id,
            title="Arrays reflection",
            entry_text="I finally understood the invariant.",
            key_takeaways=[],
            mistakes_noted=[],
            pattern_tags=["Arrays"],
        ))
        session.add(DailyLogicProgress(
            user_id=user_id,
            progress_date=week_start,
            logic_score=55.0,
            confidence_score=50.0,
        ))
        session.add(DailyLogicProgress(
            user_id=user_id,
            progress_date=today,
            logic_score=70.0,
            confidence_score=65.0,
        ))

        memory = (await session.execute(
            select(LearningMemory).where(LearningMemory.user_id == user_id)
        )).scalar_one()
        memory.weak_patterns = ["Dynamic Programming"]
        dna = (await session.execute(
            select(LogicDNA).where(LogicDNA.user_id == user_id)
        )).scalar_one()
        dna.skill_vector = {"Dynamic Programming": 20.0}
        await session.commit()

    rpt = (await client.post("/api/v1/reports/weekly/generate", headers=headers)).json()
    assert rpt["problems_solved"] == 1
    assert rpt["replays_count"] == 1
    assert rpt["journals_count"] == 1
    assert rpt["logic_score_delta"] == 15.0
    assert rpt["confidence_delta"] == 15.0
    assert rpt["most_improved_topic"] == "Arrays"
    assert "Dynamic Programming" in rpt["focus_areas"]
    assert rpt["ai_summary"]
