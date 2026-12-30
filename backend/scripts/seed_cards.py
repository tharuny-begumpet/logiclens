"""Seed the collectible Logic Card catalog (one card per core pattern).

Run from the backend directory:
    python -m scripts.seed_cards

Honors DATABASE_URL overrides, so the script can be smoke-tested against a
temporary SQLite database without touching MySQL.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.models.logic_card_definition import LogicCardDefinition

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("logiclens.seed_cards")

SEED_CARDS: list[dict[str, object]] = [
    {
        "pattern_category": "Arrays",
        "title": "The Sequential Foundation",
        "when_to_use": (
            "Reach for arrays when the data has positional meaning, when you need indexed access, "
            "or when a single ordered scan can answer the question."
        ),
        "time_complexity": "O(n) typical scan",
        "space_complexity": "O(1) extra or O(n) when a mirror array is required",
        "common_mistakes": [
            "Accessing an index before proving the array is non-empty.",
            "Assuming sortedness without checking it.",
        ],
        "interview_questions": [
            "How would you find the second largest element in one pass?",
            "When does rotating an array in-place beat allocating a new one?",
        ],
    },
    {
        "pattern_category": "Strings",
        "title": "The Character Loom",
        "when_to_use": (
            "Use string patterns when the input is textual and the answer depends on character "
            "order, frequency, or windowed substrings."
        ),
        "time_complexity": "O(n) per traversal",
        "space_complexity": "O(k) for alphabet-sized auxiliary structures",
        "common_mistakes": [
            "Off-by-one errors in slice boundaries.",
            "Ignoring empty and single-character inputs.",
        ],
        "interview_questions": [
            "How do you detect the longest substring without repeating characters?",
            "What changes when comparison must be case-insensitive?",
        ],
    },
    {
        "pattern_category": "Linked Lists",
        "title": "The Pointer Chain",
        "when_to_use": (
            "Choose linked lists when constant-time splicing matters or when the input arrives as "
            "connected nodes rather than contiguous memory."
        ),
        "time_complexity": "O(n) traversal",
        "space_complexity": "O(1) with in-place pointer rewiring",
        "common_mistakes": [
            "Losing the head reference while reversing.",
            "Forgetting to terminate the final node's next pointer.",
        ],
        "interview_questions": [
            "How do you detect a cycle without extra memory?",
            "How would you merge two sorted lists iteratively?",
        ],
    },
    {
        "pattern_category": "Stacks",
        "title": "The Last-In Lens",
        "when_to_use": (
            "Use a stack when the most recently seen element must be resolved first, as in "
            "matching, undo semantics, or monotonic nearest-larger queries."
        ),
        "time_complexity": "O(n) with amortized pushes and pops",
        "space_complexity": "O(n) worst-case stack depth",
        "common_mistakes": [
            "Popping without checking emptiness.",
            "Breaking monotonicity conditions during pops.",
        ],
        "interview_questions": [
            "How do you validate balanced brackets in one pass?",
            "When does a monotonic stack beat a sorted array?",
        ],
    },
    {
        "pattern_category": "Queues",
        "title": "The Fairness Conveyor",
        "when_to_use": (
            "Use queues when processing order must mirror arrival order, or as the backbone of "
            "breadth-first traversals and sliding windows."
        ),
        "time_complexity": "O(n) processing",
        "space_complexity": "O(w) for window-sized buffers",
        "common_mistakes": [
            "Confusing the enqueue and dequeue ends.",
            "Letting stale entries linger inside a window queue.",
        ],
        "interview_questions": [
            "How do you implement a circular queue with fixed memory?",
            "When should a deque replace two stacks?",
        ],
    },
    {
        "pattern_category": "Trees",
        "title": "The Branching Hierarchy",
        "when_to_use": (
            "Use trees when data is hierarchical or when ordered structure with log-time "
            "operations is required."
        ),
        "time_complexity": "O(n) traversal, O(log n) balanced operations",
        "space_complexity": "O(h) recursion depth",
        "common_mistakes": [
            "Missing the null-child base case.",
            "Mixing traversal orders and losing accumulation semantics.",
        ],
        "interview_questions": [
            "How do you validate a binary search tree?",
            "What does the depth-first call stack cost on a degenerate tree?",
        ],
    },
    {
        "pattern_category": "Graphs",
        "title": "The Relationship Map",
        "when_to_use": (
            "Model the input as a graph whenever entities relate pairwise — networks, "
            "prerequisites, or adjacency-constrained movement."
        ),
        "time_complexity": "O(V + E) traversal",
        "space_complexity": "O(V) for visited state",
        "common_mistakes": [
            "Failing to mark nodes visited, causing cycles.",
            "Choosing adjacency structures that hide required neighbors.",
        ],
        "interview_questions": [
            "How do you count connected components efficiently?",
            "When is a topological order the only valid answer?",
        ],
    },
    {
        "pattern_category": "Recursion",
        "title": "The Self-Similar Descent",
        "when_to_use": (
            "Apply recursion when the problem decomposes into smaller instances of itself and the "
            "base case is easy to state."
        ),
        "time_complexity": "Depends on branching factor and depth",
        "space_complexity": "O(depth) call stack",
        "common_mistakes": [
            "Omitting or misplacing the base case.",
            "Recomputing overlapping subproblems without memoization.",
        ],
        "interview_questions": [
            "How would you convert this recursion into iteration?",
            "What stack depth risk does deep recursion introduce?",
        ],
    },
    {
        "pattern_category": "Sliding Window",
        "title": "The Contiguous Sweep",
        "when_to_use": (
            "Use a sliding window when a contiguous subrange must satisfy an aggregate condition "
            "and re-scanning it fully would be wasteful."
        ),
        "time_complexity": "O(n) with incremental updates",
        "space_complexity": "O(k) for window state",
        "common_mistakes": [
            "Shrinking or growing the window with the wrong condition.",
            "Forgetting to evict state when an element leaves the window.",
        ],
        "interview_questions": [
            "What invariant lets both edges move at most n times?",
            "How does the window change when negatives appear?",
        ],
    },
    {
        "pattern_category": "Dynamic Programming",
        "title": "The State Ledger",
        "when_to_use": (
            "Choose dynamic programming when overlapping subproblems and optimal substructure "
            "exist and a state definition can capture them."
        ),
        "time_complexity": "O(states x transitions)",
        "space_complexity": "O(states), often compressible",
        "common_mistakes": [
            "Defining the DP state ambiguously.",
            "Iterating transitions in an order that uses uninitialized states.",
        ],
        "interview_questions": [
            "State the recurrence before writing the table.",
            "Which dimension can be compressed to O(1) memory?",
        ],
    },
    {
        "pattern_category": "Greedy",
        "title": "The Local Optimum Bet",
        "when_to_use": (
            "Apply greedy choices when a provable exchange argument shows local best steps "
            "compose a global optimum."
        ),
        "time_complexity": "O(n log n) with sorting",
        "space_complexity": "O(1) beyond sorted input",
        "common_mistakes": [
            "Assuming greedy correctness without a counterexample search.",
            "Sorting by a key that does not match the proof.",
        ],
        "interview_questions": [
            "Give an input where greedy fails here and DP survives.",
            "What exchange argument proves this greedy choice safe?",
        ],
    },
    {
        "pattern_category": "BFS/DFS",
        "title": "The Traversal Twins",
        "when_to_use": (
            "Pick BFS for shortest unweighted paths or level semantics; pick DFS for exhaustive "
            "paths, cycle detection, or dependency orders."
        ),
        "time_complexity": "O(V + E)",
        "space_complexity": "O(V) queue or stack",
        "common_mistakes": [
            "Using DFS where BFS layering guarantees shortest paths.",
            "Re-visiting nodes because the visited check came too late.",
        ],
        "interview_questions": [
            "Why does BFS give the shortest path only for unweighted edges?",
            "When must DFS be iterative instead of recursive?",
        ],
    },
]


async def seed_cards() -> tuple[int, int]:
    """Upsert card definitions by pattern. Returns (inserted, updated) counts."""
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
            for payload in SEED_CARDS:
                result = await session.execute(
                    select(LogicCardDefinition).where(
                        LogicCardDefinition.pattern_category == payload["pattern_category"]
                    )
                )
                existing = result.scalar_one_or_none()
                if existing is None:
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
                    inserted += 1
                else:
                    existing.title = str(payload["title"])
                    existing.when_to_use = str(payload["when_to_use"])
                    existing.time_complexity = str(payload["time_complexity"])
                    existing.space_complexity = str(payload["space_complexity"])
                    existing.common_mistakes = list(payload["common_mistakes"])  # type: ignore[assignment]
                    existing.interview_questions = list(payload["interview_questions"])  # type: ignore[assignment]
                    existing.is_active = True
                    updated += 1
            await session.commit()
    finally:
        await engine.dispose()

    logger.info("Card seed complete: %d inserted, %d updated.", inserted, updated)
    return inserted, updated


if __name__ == "__main__":
    asyncio.run(seed_cards())
