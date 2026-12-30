"""Seed the LogicLens achievements catalog.

Run from the backend directory:
    python -m scripts.seed_achievements

Honors DATABASE_URL for SQLite smoke tests.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.models.achievement import Achievement

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("logiclens.seed_achievements")

SEED_ACHIEVEMENTS: list[dict] = [
    {
        "slug": "first-solve",
        "name": "First Solve",
        "description": "Successfully solve your first problem.",
        "category": "milestone",
        "icon": "🎯",
        "xp_reward": 50,
        "coin_reward": 25,
        "title_reward": None,
        "criteria_json": {"type": "problems_solved", "threshold": 1},
    },
    {
        "slug": "ten-solver",
        "name": "10-Problem Solver",
        "description": "Solve 10 problems in the library.",
        "category": "milestone",
        "icon": "🔟",
        "xp_reward": 200,
        "coin_reward": 100,
        "title_reward": "Solver",
        "criteria_json": {"type": "problems_solved", "threshold": 10},
    },
    {
        "slug": "pattern-pioneer",
        "name": "Pattern Pioneer",
        "description": "Solve your first problem using a recognized pattern.",
        "category": "milestone",
        "icon": "🧩",
        "xp_reward": 75,
        "coin_reward": 30,
        "title_reward": "Pattern Pioneer",
        "criteria_json": {"type": "problems_solved", "threshold": 1},
    },
    {
        "slug": "streak-3",
        "name": "3-Day Streak",
        "description": "Maintain a 3-day activity streak.",
        "category": "streak",
        "icon": "🔥",
        "xp_reward": 60,
        "coin_reward": 30,
        "title_reward": None,
        "criteria_json": {"type": "streak_days", "threshold": 3},
    },
    {
        "slug": "streak-7",
        "name": "Week Warrior",
        "description": "Maintain a 7-day activity streak.",
        "category": "streak",
        "icon": "⚡",
        "xp_reward": 150,
        "coin_reward": 75,
        "title_reward": "Week Warrior",
        "criteria_json": {"type": "streak_days", "threshold": 7},
    },
    {
        "slug": "streak-30",
        "name": "Month Master",
        "description": "Maintain a 30-day activity streak.",
        "category": "streak",
        "icon": "🌟",
        "xp_reward": 500,
        "coin_reward": 250,
        "title_reward": "Month Master",
        "criteria_json": {"type": "streak_days", "threshold": 30},
    },
    {
        "slug": "journal-writer",
        "name": "Reflective Coder",
        "description": "Write your first Logic Journal entry.",
        "category": "journal",
        "icon": "📓",
        "xp_reward": 40,
        "coin_reward": 20,
        "title_reward": None,
        "criteria_json": {"type": "journals_written", "threshold": 1},
    },
    {
        "slug": "journal-5",
        "name": "Insight Collector",
        "description": "Write 5 Logic Journal entries.",
        "category": "journal",
        "icon": "📚",
        "xp_reward": 150,
        "coin_reward": 75,
        "title_reward": "Insight Collector",
        "criteria_json": {"type": "journals_written", "threshold": 5},
    },
    {
        "slug": "card-collector",
        "name": "Card Collector",
        "description": "Unlock 3 Logic Cards.",
        "category": "collection",
        "icon": "🃏",
        "xp_reward": 80,
        "coin_reward": 40,
        "title_reward": None,
        "criteria_json": {"type": "card_unlocks", "threshold": 3},
    },
    {
        "slug": "all-cards",
        "name": "Master Librarian",
        "description": "Unlock all 12 Logic Cards.",
        "category": "collection",
        "icon": "📖",
        "xp_reward": 400,
        "coin_reward": 200,
        "title_reward": "Master Librarian",
        "criteria_json": {"type": "card_unlocks", "threshold": 12},
    },
    {
        "slug": "interviewer",
        "name": "First Interview",
        "description": "Complete your first AI Mock Interview.",
        "category": "interview",
        "icon": "🎙️",
        "xp_reward": 100,
        "coin_reward": 50,
        "title_reward": None,
        "criteria_json": {"type": "mock_interviews_completed", "threshold": 1},
    },
    {
        "slug": "interview-ready",
        "name": "Interview Ready",
        "description": "Achieve an interview readiness score of 70+.",
        "category": "interview",
        "icon": "🏅",
        "xp_reward": 300,
        "coin_reward": 150,
        "title_reward": "Interview Ready",
        "criteria_json": {"type": "interview_readiness_score", "threshold": 70},
    },
    {
        "slug": "lab-escapee",
        "name": "AI Lab Escapee",
        "description": "Escape from your first world.",
        "category": "escape",
        "icon": "🔬",
        "xp_reward": 150,
        "coin_reward": 75,
        "title_reward": "AI Lab Escapee",
        "criteria_json": {"type": "worlds_escaped", "threshold": 1},
    },
    {
        "slug": "serial-escaper",
        "name": "Serial Escaper",
        "description": "Escape from 3 different worlds.",
        "category": "escape",
        "icon": "🏃",
        "xp_reward": 400,
        "coin_reward": 200,
        "title_reward": "Serial Escaper",
        "criteria_json": {"type": "worlds_escaped", "threshold": 3},
    },
    {
        "slug": "all-worlds",
        "name": "World Champion",
        "description": "Escape from all 7 worlds.",
        "category": "escape",
        "icon": "🏆",
        "xp_reward": 1000,
        "coin_reward": 500,
        "title_reward": "World Champion",
        "criteria_json": {"type": "worlds_escaped", "threshold": 7},
    },
]


async def seed_achievements() -> tuple[int, int]:
    engine = create_async_engine(settings.async_database_url)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    finally:
        await engine.dispose()

    engine = create_async_engine(settings.async_database_url)
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    inserted = 0
    updated = 0
    try:
        async with session_factory() as session:
            for payload in SEED_ACHIEVEMENTS:
                result = await session.execute(
                    select(Achievement).where(Achievement.slug == payload["slug"])
                )
                existing = result.scalar_one_or_none()
                if existing is None:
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
                    inserted += 1
                else:
                    existing.name = str(payload["name"])
                    existing.description = str(payload["description"])
                    existing.criteria_json = dict(payload["criteria_json"])
                    existing.xp_reward = int(payload["xp_reward"])
                    existing.coin_reward = int(payload["coin_reward"])
                    existing.title_reward = payload.get("title_reward")
                    existing.is_active = True
                    updated += 1
            await session.commit()
    finally:
        await engine.dispose()

    logger.info("Achievement seed complete: %d inserted, %d updated.", inserted, updated)
    return inserted, updated


if __name__ == "__main__":
    asyncio.run(seed_achievements())
