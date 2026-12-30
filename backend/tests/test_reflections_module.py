"""Async integration tests for Module 6: Logic Replay, Journal & Collectible Cards."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from scripts.seed_cards import SEED_CARDS
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401
from app.core.config import settings
from app.core.constants import CORE_PATTERNS
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.enums import ProblemDifficulty
from app.models.logic_card_definition import LogicCardDefinition
from app.models.logic_dna import LogicDNA
from app.models.logic_journal import LogicJournal
from app.models.logic_replay import LogicReplay
from app.models.problem import Problem
from app.models.user_logic_card import UserLogicCard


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


def _make_problem(
    *,
    slug: str,
    title: str,
    pattern: str,
    topic: str,
) -> Problem:
    return Problem(
        slug=slug,
        title=title,
        difficulty=ProblemDifficulty.EASY,
        pattern_category=pattern,
        topic=topic,
        languages=["python"],
        description=f"Description for {title}.",
        constraints=[],
        examples=[],
        starter_templates={"python": "print('5')\n"},
        test_cases=[
            {"input": "2 3", "expected_output": "5"},
            {"input": "-4 9", "expected_output": "5"},
        ],
        is_published=True,
    )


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
            "full_name": "Grace Hopper",
            "password": "StrongPassword123!",
            "preferred_language": "python",
        },
    )
    assert resp.status_code == 201, resp.text
    payload = resp.json()
    return payload["user"]["id"], {"Authorization": f"Bearer {payload['access_token']}"}


async def _drive_workspace_solve(
    client: AsyncClient,
    headers: dict[str, str],
    problem_id: int,
    *,
    pattern: str = "Arrays",
) -> dict:
    workspace = f"/api/v1/workspace/problems/{problem_id}"
    await client.post(
        f"{workspace}/understand",
        headers=headers,
        json={
            "input_desc": "The input is a list of integers read from standard input.",
            "output_desc": "The output is a single integer printed to standard output.",
            "constraints_desc": "List length is between 1 and 10^5 with bounded values.",
            "objective_desc": "Aggregate the values correctly in a single traversal.",
        },
    )
    await client.post(
        f"{workspace}/stage1",
        headers=headers,
        json={"pattern": pattern, "data_structure": "Hash Map", "approach": "Frequency counting"},
    )
    await client.post(
        f"{workspace}/explain",
        headers=headers,
        json={
            "explanation_text": (
                "I use the Arrays pattern with a hash map, loop once over the input, and cover the "
                "empty input edge case and a single element boundary during traversal."
            )
        },
    )
    await client.post(
        f"{workspace}/stage2",
        headers=headers,
        json={
            "algorithm_steps": ["Count frequencies"],
            "pseudocode": "for each value: count it",
            "time_complexity": "O(n)",
            "space_complexity": "O(n)",
        },
    )
    submit = await client.post(
        f"{workspace}/submit",
        headers=headers,
        json={"code": "print('5')"},
    )
    assert submit.status_code == 200, submit.text
    return submit.json()


async def _seed_problems_and_cards(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> tuple[int, int]:
    arrays_problem = _make_problem(
        slug="cards-arrays",
        title="Cards Arrays Problem",
        pattern="Arrays",
        topic="Arrays",
    )
    graphs_problem = _make_problem(
        slug="cards-graphs",
        title="Cards Graphs Problem",
        pattern="Graphs",
        topic="Graphs",
    )
    async with db_session_factory() as session:
        for problem in (arrays_problem, graphs_problem):
            session.add(problem)
        for payload in SEED_CARDS:
            session.add(
                LogicCardDefinition(
                    pattern_category=str(payload["pattern_category"]),
                    title=str(payload["title"]),
                    when_to_use=str(payload["when_to_use"]),
                    time_complexity=str(payload["time_complexity"]),
                    space_complexity=str(payload["space_complexity"]),
                    common_mistakes=list(payload["common_mistakes"]),  # type: ignore[arg-type]
                    interview_questions=list(payload["interview_questions"]),  # type: ignore[arg-type]
                    is_active=True,
                )
            )
        await session.commit()
        return arrays_problem.id, graphs_problem.id


async def test_module6_requires_auth(client: AsyncClient) -> None:
    problem_id = 1
    paths = [
        ("POST", "/api/v1/replays/problems/{pid}/generate", {"note": None}, problem_id),
        ("GET", "/api/v1/replays", None, None),
        ("GET", "/api/v1/replays/1", None, None),
        ("POST", "/api/v1/journal", {"problem_id": 1, "what_clicked": "The window invariant finally made sense."}, None),
        ("GET", "/api/v1/journal", None, None),
        ("PATCH", "/api/v1/journal/1", {"what_clicked": "Updated reflection text here."}, None),
        ("DELETE", "/api/v1/journal/1", None, None),
        ("GET", "/api/v1/cards", None, None),
        ("GET", "/api/v1/cards/1", None, None),
    ]
    for method, path, body, pid in paths:
        url = path.replace("{pid}", str(pid)) if pid is not None else path
        response = await client.request(method, url, json=body)
        assert response.status_code == 401, (method, url, response.status_code)


async def test_replay_generation_list_and_detail(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    _, headers = await _register_and_headers(client, "replay@logiclens.dev", "replay_user")
    arrays_problem_id, graphs_problem_id = await _seed_problems_and_cards(db_session_factory)

    missing_session = await client.post(
        "/api/v1/replays/problems/999999/generate",
        headers=headers,
        json={"note": "n/a"},
    )
    assert missing_session.status_code == 404

    submit_payload = await _drive_workspace_solve(client, headers, arrays_problem_id)
    assert submit_payload["newly_unlocked_cards"] == ["Arrays"]
    assert submit_payload["prompts"]["view_replay"] is True
    assert submit_payload["prompts"]["write_journal"] is True

    generated = await client.post(
        f"/api/v1/replays/problems/{arrays_problem_id}/generate",
        headers=headers,
        json={"note": "Second attempt reflection."},
    )
    assert generated.status_code == 201, generated.text
    detail = generated.json()
    titles = [step["title"] for step in detail["steps"]]
    assert titles[0] == "Session note"
    assert any(title.startswith("Started with") for title in titles)
    assert "Reasoned before code" in titles
    assert "Drafted the algorithm" in titles
    assert titles[-1] == "Solved successfully"
    assert detail["summary"]["status"] == "completed"
    assert detail["summary"]["problem_pattern"] == "Arrays"
    assert detail["insight"]["source"] == "fallback"
    assert detail["insight"]["message"]

    regenerated = await client.post(
        f"/api/v1/replays/problems/{arrays_problem_id}/generate",
        headers=headers,
    )
    assert regenerated.status_code == 201

    async with db_session_factory() as session:
        count = await session.execute(select(func.count(LogicReplay.id)))
        assert int(count.scalar_one()) == 1

    replayed_problem_two = await _drive_workspace_solve(client, headers, graphs_problem_id)
    assert replayed_problem_two["newly_unlocked_cards"] == ["Graphs"]

    await client.post(
        f"/api/v1/replays/problems/{graphs_problem_id}/generate",
        headers=headers,
    )

    all_replays = (await client.get("/api/v1/replays", headers=headers)).json()
    assert len(all_replays["items"]) == 2

    arrays_only = (
        await client.get("/api/v1/replays?pattern=Arrays", headers=headers)
    ).json()
    assert len(arrays_only["items"]) == 1
    assert arrays_only["items"][0]["problem_pattern"] == "Arrays"

    problem_filter = (
        await client.get(f"/api/v1/replays?problem_id={graphs_problem_id}", headers=headers)
    ).json()
    assert len(problem_filter["items"]) == 1
    assert problem_filter["items"][0]["problem_pattern"] == "Graphs"

    replay_id = all_replays["items"][0]["id"]
    fetched = await client.get(f"/api/v1/replays/{replay_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["steps"]

    assert (
        await client.get("/api/v1/replays/999999", headers=headers)
    ).status_code == 404


async def test_journal_create_list_update_delete(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "journal@logiclens.dev", "journal_user")
    arrays_problem_id, _ = await _seed_problems_and_cards(db_session_factory)

    unknown_problem = await client.post(
        "/api/v1/journal",
        headers=headers,
        json={"problem_id": 999999, "what_clicked": "Nothing to reflect on yet here."},
    )
    assert unknown_problem.status_code == 404

    created = await client.post(
        "/api/v1/journal",
        headers=headers,
        json={
            "problem_id": arrays_problem_id,
            "what_clicked": (
                "Naming the window invariant out loud made the shrinking condition obvious "
                "before I wrote a single line of code."
            ),
            "mistakes_made": "I initially shrank the window too eagerly and lost the best answer.",
            "key_takeaway": "State the invariant first, then let the pointers follow it.",
            "confidence_rating": 4,
        },
    )
    assert created.status_code == 201, created.text
    entry = created.json()
    assert entry["problem_title"] == "Cards Arrays Problem"
    assert entry["pattern_category"] == "Arrays"
    assert entry["confidence_rating"] == 4
    assert entry["ai_summary"]["source"] == "fallback"
    assert entry["ai_summary"]["key_insight"]
    assert entry["ai_summary"]["common_pitfall"].startswith("I initially shrank")
    assert entry["ai_summary"]["review_tip"]
    entry_id = entry["id"]

    async with db_session_factory() as session:
        row = (
            await session.execute(select(LogicJournal).where(LogicJournal.id == entry_id))
        ).scalar_one()
        assert row.user_id == user_id
        assert row.ai_summary_json is not None
        assert row.key_takeaways == ["State the invariant first, then let the pointers follow it."]

    second_user_id, second_headers = await _register_and_headers(
        client, "journal2@logiclens.dev", "journal_user2"
    )
    foreign_patch = await client.patch(
        f"/api/v1/journal/{entry_id}",
        headers=second_headers,
        json={"what_clicked": "Trying to edit someone else's reflection here."},
    )
    assert foreign_patch.status_code == 404
    assert second_user_id != user_id

    updated = await client.patch(
        f"/api/v1/journal/{entry_id}",
        headers=headers,
        json={
            "what_clicked": (
                "On reflection, the biggest unlock was writing the traversal order in plain words "
                "before touching syntax."
            ),
            "confidence_rating": 5,
        },
    )
    assert updated.status_code == 200
    updated_entry = updated.json()
    assert updated_entry["confidence_rating"] == 5
    assert updated_entry["ai_summary"]["key_insight"].startswith("On reflection")

    pattern_filtered = (
        await client.get("/api/v1/journal?pattern=Arrays", headers=headers)
    ).json()
    assert len(pattern_filtered["items"]) == 1

    searched = (
        await client.get("/api/v1/journal?search=traversal", headers=headers)
    ).json()
    assert len(searched["items"]) == 1

    missing_topic = (
        await client.get("/api/v1/journal?topic=Graphs", headers=headers)
    ).json()
    assert missing_topic["has_data"] is False

    deleted = await client.delete(f"/api/v1/journal/{entry_id}", headers=headers)
    assert deleted.status_code == 200

    assert (
        await client.patch(
            f"/api/v1/journal/{entry_id}",
            headers=headers,
            json={"what_clicked": "Editing a deleted entry should not work."},
        )
    ).status_code == 404


async def test_cards_unlock_rules_and_details(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    user_id, headers = await _register_and_headers(client, "cards@logiclens.dev", "cards_user")
    arrays_problem_id, graphs_problem_id = await _seed_problems_and_cards(db_session_factory)

    initial = (await client.get("/api/v1/cards", headers=headers)).json()
    assert len(initial["items"]) == 12
    assert initial["unlocked_count"] == 0
    assert {item["pattern"] for item in initial["items"]} == set(CORE_PATTERNS)
    assert all(item["unlocked"] is False for item in initial["items"])

    await _drive_workspace_solve(client, headers, arrays_problem_id)

    after_solve = (await client.get("/api/v1/cards", headers=headers)).json()
    by_pattern = {item["pattern"]: item for item in after_solve["items"]}
    assert by_pattern["Arrays"]["unlocked"] is True
    assert by_pattern["Arrays"]["solved_count"] == 1
    assert by_pattern["Arrays"]["unlock_reason"] == "solved_problem"
    assert by_pattern["Graphs"]["unlocked"] is False
    assert after_solve["unlocked_count"] == 1

    async with db_session_factory() as session:
        unlock_rows = (
            await session.execute(select(UserLogicCard).where(UserLogicCard.user_id == user_id))
        ).scalars()
        assert len(list(unlock_rows)) == 1

    async with db_session_factory() as session:
        dna = (
            await session.execute(select(LogicDNA).where(LogicDNA.user_id == user_id))
        ).scalar_one()
        vector = dict(dna.skill_vector) if isinstance(dna.skill_vector, dict) else {}
        vector["Graphs"] = 72.0
        dna.skill_vector = vector
        await session.commit()

    after_mastery = (await client.get("/api/v1/cards", headers=headers)).json()
    by_pattern_after = {item["pattern"]: item for item in after_mastery["items"]}
    assert by_pattern_after["Graphs"]["unlocked"] is True
    assert by_pattern_after["Graphs"]["unlock_reason"] == "pattern_mastery"
    assert by_pattern_after["Graphs"]["mastery_percent"] == 72.0
    assert after_mastery["unlocked_count"] == 2

    arrays_card_id = by_pattern_after["Arrays"]["id"]
    graphs_card_id = by_pattern_after["Graphs"]["id"]

    unlocked_detail = (
        await client.get(f"/api/v1/cards/{arrays_card_id}", headers=headers)
    ).json()
    assert unlocked_detail["unlocked"] is True
    assert unlocked_detail["when_to_use"]
    assert unlocked_detail["time_complexity"]
    assert len(unlocked_detail["common_mistakes"]) >= 1
    assert len(unlocked_detail["interview_questions"]) >= 1

    mastery_detail = (
        await client.get(f"/api/v1/cards/{graphs_card_id}", headers=headers)
    ).json()
    assert mastery_detail["unlocked"] is True

    still_locked_id = next(
        item["id"] for item in after_mastery["items"] if item["pattern"] == "Stacks"
    )
    locked_detail = (
        await client.get(f"/api/v1/cards/{still_locked_id}", headers=headers)
    ).json()
    assert locked_detail["unlocked"] is False
    assert locked_detail["when_to_use"] is None
    assert locked_detail["common_mistakes"] == []
    assert locked_detail["mastery_percent"] == 0.0

    assert (await client.get("/api/v1/cards/999999", headers=headers)).status_code == 404


def test_seed_cards_shape() -> None:
    assert len(SEED_CARDS) == 12
    assert {str(item["pattern_category"]) for item in SEED_CARDS} == set(CORE_PATTERNS)
    for item in SEED_CARDS:
        assert str(item["title"]).strip()
        assert str(item["when_to_use"]).strip()
        assert str(item["time_complexity"]).strip()
        assert str(item["space_complexity"]).strip()
        assert len(item["common_mistakes"]) >= 2  # type: ignore[arg-type]
        assert len(item["interview_questions"]) >= 2  # type: ignore[arg-type]
