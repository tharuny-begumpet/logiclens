"""Seed the 7 LogicLens themed worlds with 5-room config definitions.

Run from the backend directory:
    python -m scripts.seed_worlds

Honors DATABASE_URL for SQLite smoke tests.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.models.world import World

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("logiclens.seed_worlds")


def _bug_room(lang: str, snippet: str, options: list[str], correct: int) -> dict:
    return {
        "language": lang,
        "snippet": snippet,
        "options": options,
        "correct_option_index": correct,
    }


SEED_WORLDS: list[dict] = [
    {
        "slug": "ai-research-lab",
        "title": "AI Programming Research Lab",
        "description": "The entry point to LogicLens. Navigate pattern puzzles in a research setting.",
        "theme": "research",
        "difficulty_tier": "starter",
        "order_index": 0,
        "icon": "🔬",
        "color_theme": "indigo",
        "unlock_criteria": None,
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern and data structure best solves counting unique elements?",
                "expected_pattern": "Arrays",
                "expected_data_structure": "Hash Map",
            },
            "room2": {
                "prompt": "Order the algorithm steps for a frequency-count solution.",
                "correct_steps": [
                    "Initialize an empty hash map",
                    "Iterate over each element in the array",
                    "Increment the element count in the map",
                    "Return the map",
                ],
            },
            "room3": _bug_room(
                "python",
                "def count_unique(arr):\n    seen = set()\n    for x in arr:\n        seen.add(x)\n    return len(seen) - 1  # bug here",
                [
                    "The loop should use range(len(arr))",
                    "The return should be `len(seen)` not `len(seen) - 1`",
                    "seen should be a list not a set",
                    "arr is never iterated",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the full IPO and complexity for a frequency-map solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "first-unique-character",
                "language": "python",
                "test_cases": [
                    {"input": "logiclens", "expected_output": "0"},
                    {"input": "aabb", "expected_output": "-1"},
                ],
            },
        },
    },
    {
        "slug": "array-island",
        "title": "Array Island",
        "description": "Survive the island by mastering array traversal and two-pointer techniques.",
        "theme": "island",
        "difficulty_tier": "easy",
        "order_index": 1,
        "icon": "🏝️",
        "color_theme": "emerald",
        "unlock_criteria": {"escape_world": "ai-research-lab"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern solves finding a pair that sums to a target?",
                "expected_pattern": "Arrays",
                "expected_data_structure": "Hash Map",
            },
            "room2": {
                "prompt": "Order the algorithm steps for a two-pass hash-map sum solution.",
                "correct_steps": [
                    "Create an empty map of value → index",
                    "First pass: populate the map",
                    "Second pass: check if complement exists",
                    "Return the matching indices",
                ],
            },
            "room3": _bug_room(
                "python",
                "def two_sum(nums, target):\n    seen = {}\n    for i, v in enumerate(nums):\n        comp = target + v  # bug\n        if comp in seen:\n            return [seen[comp], i]\n        seen[v] = i\n    return []",
                [
                    "The return should be an empty list",
                    "comp should be `target - v`, not `target + v`",
                    "seen should be a set",
                    "enumerate is unnecessary",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity of a hash-map two-sum solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "first-unique-character",
                "language": "python",
                "test_cases": [
                    {"input": "2 3", "expected_output": "5"},
                    {"input": "-4 9", "expected_output": "5"},
                ],
            },
        },
    },
    {
        "slug": "string-forest",
        "title": "String Forest",
        "description": "Find your way through the forest by mastering string manipulation.",
        "theme": "forest",
        "difficulty_tier": "easy",
        "order_index": 2,
        "icon": "🌲",
        "color_theme": "green",
        "unlock_criteria": {"escape_world": "array-island"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern reverses words in a sentence?",
                "expected_pattern": "Strings",
                "expected_data_structure": "Array",
            },
            "room2": {
                "prompt": "Order the steps to reverse words in a sentence.",
                "correct_steps": [
                    "Split the sentence by spaces",
                    "Reverse the resulting list",
                    "Join with space separator",
                    "Return the result",
                ],
            },
            "room3": _bug_room(
                "python",
                "def reverse_words(s):\n    words = s.split(' ')\n    words.sort()  # bug\n    return ' '.join(words)",
                [
                    "split should use `None` as delimiter",
                    "`words.sort()` should be `words.reverse()` or `words[::-1]`",
                    "join should use `,` separator",
                    "words is unnecessary",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity of a word-reverse solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "reverse-words",
                "language": "python",
                "test_cases": [
                    {"input": "think before code", "expected_output": "code before think"},
                    {"input": "a", "expected_output": "a"},
                ],
            },
        },
    },
    {
        "slug": "tree-heights",
        "title": "Tree Heights",
        "description": "Climb and traverse tree structures to find the tallest peaks.",
        "theme": "trees",
        "difficulty_tier": "medium",
        "order_index": 3,
        "icon": "🌳",
        "color_theme": "lime",
        "unlock_criteria": {"escape_world": "string-forest"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern computes the depth of a binary tree?",
                "expected_pattern": "Trees",
                "expected_data_structure": "Tree",
            },
            "room2": {
                "prompt": "Order the steps for a recursive max-depth algorithm.",
                "correct_steps": [
                    "If node is null, return 0",
                    "Recursively compute left subtree depth",
                    "Recursively compute right subtree depth",
                    "Return 1 + max(left, right)",
                ],
            },
            "room3": _bug_room(
                "python",
                "def max_depth(root):\n    if not root:\n        return 0\n    return max_depth(root.left) + max_depth(root.right)  # bug",
                [
                    "The base case should return -1",
                    "Should return `1 + max(left, right)` not `left + right`",
                    "Should use min not max",
                    "root.left and root.right are unnecessary",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity of a recursive depth solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "tree-max-depth",
                "language": "python",
                "test_cases": [
                    {"input": "3", "expected_output": "3"},
                    {"input": "1", "expected_output": "1"},
                ],
            },
        },
    },
    {
        "slug": "graph-volcano",
        "title": "Graph Volcano",
        "description": "Navigate the volcanic graph islands using BFS and DFS techniques.",
        "theme": "volcano",
        "difficulty_tier": "medium",
        "order_index": 4,
        "icon": "🌋",
        "color_theme": "orange",
        "unlock_criteria": {"escape_world": "tree-heights"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern validates a graph as a valid tree?",
                "expected_pattern": "Graphs",
                "expected_data_structure": "Graph",
            },
            "room2": {
                "prompt": "Order the steps for a BFS valid-tree check.",
                "correct_steps": [
                    "Build adjacency list from edges",
                    "BFS from node 0, track visited",
                    "Check all nodes were visited exactly once",
                    "Confirm edges == n-1",
                ],
            },
            "room3": _bug_room(
                "python",
                "def valid_tree(n, edges):\n    if len(edges) != n - 1:\n        return False\n    visited = set()\n    queue = [0]\n    while queue:\n        node = queue.pop()  # bug: should be queue.pop(0) for BFS\n        if node in visited: return False\n        visited.add(node)\n    return len(visited) == n",
                [
                    "Should check len(edges) != n",
                    "`queue.pop()` should be `queue.pop(0)` for BFS order",
                    "visited should be a list",
                    "The return should check len(edges) == n",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity for a BFS tree-validity check.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "graph-valid-tree",
                "language": "python",
                "test_cases": [
                    {"input": "5 [[0,1],[0,2],[0,3],[1,4]]", "expected_output": "true"},
                    {"input": "4 [[0,1],[2,3]]", "expected_output": "false"},
                ],
            },
        },
    },
    {
        "slug": "dp-desert",
        "title": "Dynamic Programming Desert",
        "description": "Survive the arid desert by memorizing optimal sub-structures.",
        "theme": "desert",
        "difficulty_tier": "hard",
        "order_index": 5,
        "icon": "🏜️",
        "color_theme": "amber",
        "unlock_criteria": {"escape_world": "graph-volcano"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern counts the ways to climb stairs taking 1 or 2 steps?",
                "expected_pattern": "Dynamic Programming",
                "expected_data_structure": "Array",
            },
            "room2": {
                "prompt": "Order the steps for a bottom-up DP stair-climbing solution.",
                "correct_steps": [
                    "Handle base cases n=1 and n=2",
                    "Initialize dp[1]=1 and dp[2]=2",
                    "For each step from 3 to n: dp[i] = dp[i-1] + dp[i-2]",
                    "Return dp[n]",
                ],
            },
            "room3": _bug_room(
                "python",
                "def climb_stairs(n):\n    if n <= 1: return 1\n    dp = [0] * (n + 1)\n    dp[1] = 1; dp[2] = 2\n    for i in range(3, n + 1):\n        dp[i] = dp[i - 1] * dp[i - 2]  # bug",
                [
                    "dp[1] should be 2",
                    "`dp[i - 1] * dp[i - 2]` should be `dp[i - 1] + dp[i - 2]`",
                    "range should start at 2",
                    "dp size should be n not n+1",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity for a DP stair-climbing solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "climbing-stairs",
                "language": "python",
                "test_cases": [
                    {"input": "3", "expected_output": "3"},
                    {"input": "1", "expected_output": "1"},
                ],
            },
        },
    },
    {
        "slug": "interview-city",
        "title": "Interview City",
        "description": "The final challenge — prove your readiness across all patterns.",
        "theme": "city",
        "difficulty_tier": "hard",
        "order_index": 6,
        "icon": "🏙️",
        "color_theme": "slate",
        "unlock_criteria": {"escape_world": "dp-desert"},
        "rooms_config_json": {
            "room1": {
                "prompt": "What pattern finds the minimum-length subarray summing to target?",
                "expected_pattern": "Sliding Window",
                "expected_data_structure": "Array",
            },
            "room2": {
                "prompt": "Order the steps for a sliding-window min-subarray solution.",
                "correct_steps": [
                    "Initialize left pointer, current sum, and min length",
                    "Expand right pointer and add to sum",
                    "While sum >= target: update min length and shrink left",
                    "Return min length or 0 if none found",
                ],
            },
            "room3": _bug_room(
                "python",
                "def min_subarray(nums, target):\n    left = 0; total = 0; min_len = float('inf')\n    for right in range(len(nums)):\n        total += nums[right]\n        while total >= target:\n            min_len = min(min_len, right - left)  # bug: off by one\n            total -= nums[left]\n            left += 1\n    return 0 if min_len == float('inf') else min_len",
                [
                    "left should start at 1",
                    "`right - left` should be `right - left + 1`",
                    "total should be initialized to target",
                    "while should be if",
                ],
                1,
            ),
            "room4": {
                "prompt": "Describe the IPO and complexity for a sliding-window solution.",
                "expected_time_complexity": "O(n)",
            },
            "room5": {
                "problem_slug": "min-size-subarray-sum",
                "language": "python",
                "test_cases": [
                    {"input": "[2,3,1,2,4,3] 7", "expected_output": "2"},
                    {"input": "[1,2] 10", "expected_output": "0"},
                ],
            },
        },
    },
]


async def seed_worlds() -> tuple[int, int]:
    """Upsert world definitions by slug. Returns (inserted, updated) counts."""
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
            for payload in SEED_WORLDS:
                result = await session.execute(
                    select(World).where(World.slug == payload["slug"])
                )
                existing = result.scalar_one_or_none()
                if existing is None:
                    session.add(
                        World(
                            slug=str(payload["slug"]),
                            title=str(payload["title"]),
                            description=str(payload["description"]),
                            theme=str(payload["theme"]),
                            difficulty_tier=str(payload["difficulty_tier"]),
                            order_index=int(payload["order_index"]),
                            icon=str(payload["icon"]),
                            color_theme=str(payload["color_theme"]),
                            unlock_criteria=payload.get("unlock_criteria"),
                            rooms_config_json=dict(payload["rooms_config_json"]),
                            is_active=True,
                        )
                    )
                    inserted += 1
                else:
                    existing.title = str(payload["title"])
                    existing.description = str(payload["description"])
                    existing.icon = str(payload["icon"])
                    existing.color_theme = str(payload["color_theme"])
                    existing.unlock_criteria = payload.get("unlock_criteria")
                    existing.rooms_config_json = dict(payload["rooms_config_json"])
                    existing.is_active = True
                    updated += 1
            await session.commit()
    finally:
        await engine.dispose()

    logger.info("World seed complete: %d inserted, %d updated.", inserted, updated)
    return inserted, updated


if __name__ == "__main__":
    asyncio.run(seed_worlds())
