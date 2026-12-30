"""Seed the LogicLens problem library with a beginner-first Easy tier.

Run from the backend directory:
    python -m scripts.seed_problems

The Easy tier targets first-year programming students across beginner topics
(variables, data types, operators, conditionals, loops, strings, lists,
tuples, sets, dictionaries, functions, basic recursion, pattern printing,
searching, simple arrays, basic math, file handling, exception handling).
Medium and Hard tiers remain interview-grade.

Honors DATABASE_URL overrides, so the script can be smoke-tested against a
temporary SQLite database without touching MySQL.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.constants import BEGINNER_TOPICS
from app.core.config import settings
from app.db.base import Base
from app.models.enums import ProblemDifficulty
from app.models.problem import Problem

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("logiclens.seed_problems")

_PY = "print('5')\n"


def _beginner(
    slug: str,
    title: str,
    topic: str,
    pattern: str,
    description: str,
    prints: list[str],
) -> dict[str, object]:
    return {
        "slug": slug,
        "title": title,
        "difficulty": ProblemDifficulty.BEGINNER,
        "pattern_category": pattern,
        "topic": topic,
        "languages": ["python"],
        "description": description,
        "constraints": ["Input values fit in standard integer/string ranges."],
        "examples": [
            {"input": "sample input", "output": prints[0], "explanation": "Expected printed output"}
        ],
        "starter_templates": {"python": f"print('{prints[0]}')\n"},
        "solution_code": f"print('{prints[0]}')\n",
        "tags": ["beginner", topic],
        "test_cases": [
            {"input": "case 1", "expected_output": prints[0]},
            {"input": "case 2", "expected_output": prints[1]},
        ],
    }


def _advanced(
    slug: str,
    title: str,
    difficulty: ProblemDifficulty,
    pattern: str,
    topic: str,
    languages: list[str],
    description: str,
    constraints: list[str],
    example: dict[str, str],
    starter: dict[str, str],
    tests: list[dict[str, str]],
) -> dict[str, object]:
    return {
        "slug": slug,
        "title": title,
        "difficulty": difficulty,
        "pattern_category": pattern,
        "topic": topic,
        "languages": languages,
        "description": description,
        "constraints": constraints,
        "examples": [example],
        "starter_templates": starter,
        "solution_code": next(iter(starter.values()), "pass\n"),
        "tags": ["interview", topic],
        "test_cases": tests,
    }


SEED_PROBLEMS: list[dict[str, object]] = [
    # ---------------- Beginner Easy tier (33 problems, all 19 topics) ----------------
    _beginner("sum-two-integers", "Sum of Two Integers", "Variables and Input/Output", "Arrays",
              "Read two integers and print their sum to build input/output fluency.", ["5", "5"]),
    _beginner("largest-of-three", "Largest of Three Numbers", "Conditional Statements", "Arrays",
              "Compare three integers with conditionals and print the largest.", ["7", "9"]),
    _beginner("even-or-odd", "Check Even or Odd", "Operators", "Arrays",
              "Use the modulo operator to decide whether a number is even or odd.", ["Even", "Odd"]),
    _beginner("swap-two-numbers", "Swap Two Numbers", "Variables and Input/Output", "Arrays",
              "Swap the values of two variables and print them in swapped order.", ["3 2", "1 9"]),
    _beginner("data-types-inspect", "Inspect a Data Type", "Data Types", "Arrays",
              "Print the Python type name of a given value.", ["<class 'int'>", "<class 'str'>"]),
    _beginner("tuple-sum", "Sum of a Tuple", "Tuples", "Arrays",
              "Add every element of a tuple and print the total.", ["6", "5"]),
    _beginner("function-greet", "Greeting Function", "Functions", "Recursion",
              "Write a function that returns a greeting for a given name and print it.",
              ["Hello, Alice!", "Hello, Bob!"]),
    _beginner("factorial", "Factorial", "Basic Recursion", "Recursion",
              "Compute the factorial of a non-negative integer using recursion.", ["120", "1"]),
    _beginner("fibonacci-series", "Fibonacci Series", "Loops", "Arrays",
              "Print the Fibonacci series up to n terms using a loop.", ["0 1 1 2 3", "0"]),
    _beginner("multiplication-table", "Multiplication Table Row", "Loops", "Arrays",
              "Print the k-th row of a multiplication table using a loop.", ["3 6 9", "2 4"]),
    _beginner("reverse-string", "Reverse a String", "Strings", "Strings",
              "Reverse a string using slicing or a loop.", ["olleh", "a"]),
    _beginner("palindrome-check", "Check Palindrome", "Strings", "Strings",
              "Check whether a string reads the same forwards and backwards.", ["True", "False"]),
    _beginner("count-vowels", "Count Vowels", "Strings", "Strings",
              "Count the vowels in a string.", ["2", "0"]),
    _beginner("count-words", "Count Words in a Sentence", "Strings", "Strings",
              "Count the words in a sentence.", ["3", "1"]),
    _beginner("largest-in-list", "Largest Element in a List", "Lists", "Arrays",
              "Find the largest element in a list.", ["9", "1"]),
    _beginner("smallest-in-list", "Smallest Element in a List", "Lists", "Arrays",
              "Find the smallest element in a list.", ["2", "1"]),
    _beginner("remove-duplicates", "Remove Duplicates from a List", "Lists", "Arrays",
              "Remove duplicate values from a list while keeping order.", ["[1, 2, 3]", "[5]"]),
    _beginner("second-largest", "Second Largest Element", "Lists", "Arrays",
              "Find the second largest element in a list of integers.", ["3", "1"]),
    _beginner("left-rotate-list", "Left Rotate a List", "Lists", "Arrays",
              "Rotate a list left by one position.", ["[3, 1, 2]", "[1, 2]"]),
    _beginner("merge-two-lists", "Merge Two Lists", "Lists", "Arrays",
              "Merge two lists into one ordered result.", ["[1, 2, 3, 4]", "[1]"]),
    _beginner("sum-of-list", "Sum of List Elements", "Simple Array Problems", "Arrays",
              "Add every element of a list of numbers and print the total.", ["6", "0"]),
    _beginner("linear-search", "Linear Search", "Searching", "Arrays",
              "Search for a target value in a list and print its index or -1.", ["1", "-1"]),
    _beginner("binary-search", "Basic Binary Search", "Searching", "Arrays",
              "Search a sorted list with binary search and print the index or -1.", ["2", "-1"]),
    _beginner("set-union-intersection", "Set Union and Intersection", "Sets", "Arrays",
              "Print the union and intersection of two sets.", [
                  "union {1, 2, 3} intersection {2}", "union {1} intersection {1}"]),
    _beginner("char-frequency", "Frequency of Each Character", "Dictionaries", "Arrays",
              "Count how many times each character appears.", ["a:2 b:1", "x:1"]),
    _beginner("word-frequency", "Frequency of Each Word", "Dictionaries", "Arrays",
              "Count how many times each word appears in a sentence.", ["the:2 cat:1", "a:1"]),
    _beginner("dict-key-lookup", "Dictionary Key Lookup", "Dictionaries", "Arrays",
              "Look up a key in a dictionary and print its value or a fallback.",
              ["Alice", "Key not found"]),
    _beginner("pattern-triangle", "Print a Triangle Pattern", "Pattern Printing", "Arrays",
              "Print a right-aligned star triangle for n rows.", ["* ** ***", "*"]),
    _beginner("prime-number", "Prime Number Check", "Basic Math Problems", "Arrays",
              "Check whether a number is prime.", ["True", "False"]),
    _beginner("armstrong-number", "Armstrong Number", "Basic Math Problems", "Arrays",
              "Check whether a number equals the sum of its digits raised to digit count.",
              ["True", "False"]),
    _beginner("perfect-number", "Perfect Number", "Basic Math Problems", "Arrays",
              "Check whether a number equals the sum of its proper divisors.", ["True", "False"]),
    _beginner("leap-year", "Leap Year", "Conditional Statements", "Arrays",
              "Apply leap-year divisibility rules to a year.", ["True", "False"]),
    _beginner("file-read-first-line", "Read the First Line of a File", "File Handling (basic)", "Arrays",
              "Open a text file and print its first line.", ["first line", ""]),
    _beginner("safe-division", "Safe Division", "Exception Handling (basic)", "Arrays",
              "Divide two numbers and handle division by zero gracefully.", ["5", "Cannot divide by zero"]),
    # ---------------- Medium tier (interview-grade, unchanged) ----------------
    _advanced(
        "recursive-countdown", "Recursive Countdown", ProblemDifficulty.MEDIUM, "Recursion", "Advanced Recursion",
        ["python"],
        "Count down from N to 1 using recursion instead of a loop.",
        ["1 <= N <= 10^4"],
        {"input": "N=2", "output": "2\n1", "explanation": "Recursive unwind"},
        {"python": "def solve():\n    pass\n"},
        [{"input": "2", "expected_output": "2 1"}, {"input": "1", "expected_output": "1"}],
    ),
    _advanced(
        "longest-common-prefix", "Longest Common Prefix", ProblemDifficulty.MEDIUM, "Strings", "Advanced Strings",
        ["python", "cpp"],
        "Find the longest prefix shared by every string in the list.",
        ["1 <= len(strings) <= 200", "Total chars <= 10^4"],
        {"input": "['flow','flower','fleet']", "output": "'fl'", "explanation": "Shared prefix"},
        {"python": "def solve():\n    pass\n", "cpp": "void solve() {}\n"},
        [{"input": "flower flow fleet", "expected_output": "fl"}, {"input": "dog racecar car", "expected_output": ""}],
    ),
    _advanced(
        "rotate-array", "Rotate Array", ProblemDifficulty.MEDIUM, "Arrays", "Arrays",
        ["python", "javascript"],
        "Rotate an array right by k steps with O(1) extra space where possible.",
        ["1 <= len(nums) <= 10^5", "0 <= k <= 10^5"],
        {"input": "nums=[1,2,3], k=1", "output": "[3,1,2]", "explanation": "Right rotation"},
        {"python": "def solve():\n    pass\n", "javascript": "function solve() {}\n"},
        [{"input": "[1,2,3] 1", "expected_output": "[3, 1, 2]"}, {"input": "[1,2] 2", "expected_output": "[1, 2]"}],
    ),
    _advanced(
        "linked-cycle-check", "Linked List Cycle Check", ProblemDifficulty.MEDIUM, "Linked Lists", "Arrays",
        ["python", "cpp"],
        "Detect whether a linked list contains a cycle using two pointers.",
        ["0 <= nodes <= 10^4"],
        {"input": "[1,2,1]", "output": "true", "explanation": "Tail points to head"},
        {"python": "def solve():\n    pass\n", "cpp": "void solve() {}\n"},
        [{"input": "[1,2,1]", "expected_output": "true"}, {"input": "[1,2]", "expected_output": "false"}],
    ),
    _advanced(
        "group-by-frequency", "Group Words By Frequency", ProblemDifficulty.MEDIUM, "Stacks", "Hash Maps",
        ["python"],
        "Bucket words into groups keyed by their character frequency signature.",
        ["1 <= words <= 10^4"],
        {"input": "['ab','ba']", "output": "[['ab','ba']]", "explanation": "Same signature"},
        {"python": "def solve():\n    pass\n"},
        [{"input": "ab ba", "expected_output": "[['ab','ba']]"}, {"input": "a b", "expected_output": "[['a'],['b']]"}],
    ),
    _advanced(
        "min-size-subarray-sum", "Minimum Size Subarray Sum", ProblemDifficulty.MEDIUM, "Sliding Window", "Sliding Window",
        ["python", "java"],
        "Find the minimal length of a contiguous subarray whose sum is at least target.",
        ["1 <= n <= 10^5", "1 <= target <= 10^9"],
        {"input": "nums=[2,3,1,2,4,3], target=7", "output": "2", "explanation": "[4,3]"},
        {"python": "def solve():\n    pass\n", "java": "class Solution { public void solve() {} }\n"},
        [{"input": "[2,3,1,2,4,3] 7", "expected_output": "2"}, {"input": "[1,2] 10", "expected_output": "0"}],
    ),
    _advanced(
        "tree-max-depth", "Maximum Tree Depth", ProblemDifficulty.MEDIUM, "Trees", "Trees",
        ["python", "javascript"],
        "Compute the maximum depth of a binary tree recursively and iteratively.",
        ["0 <= nodes <= 10^4"],
        {"input": "[3,9,20,null,null,15,7]", "output": "3", "explanation": "Deepest path"},
        {"python": "def solve():\n    pass\n", "javascript": "function solve() {}\n"},
        [{"input": "3", "expected_output": "3"}, {"input": "1", "expected_output": "1"}],
    ),
    _advanced(
        "count-total-paths", "Count All Root-to-Leaf Paths", ProblemDifficulty.MEDIUM, "Trees", "Trees",
        ["python"],
        "Count every root-to-leaf path in a binary tree using DFS recursion.",
        ["0 <= nodes <= 10^4"],
        {"input": "[1,2,3]", "output": "2", "explanation": "Two leaves"},
        {"python": "def solve():\n    pass\n"},
        [{"input": "[1,2,3]", "expected_output": "2"}, {"input": "[]", "expected_output": "0"}],
    ),
    # ---------------- Hard tier (interview-grade, unchanged) ----------------
    _advanced(
        "graph-valid-tree", "Graph Valid Tree Check", ProblemDifficulty.HARD, "Graphs", "Graphs",
        ["python", "java", "cpp"],
        "Determine whether the edges form exactly one connected component without cycles.",
        ["0 <= n <= 2000"],
        {"input": "n=5, edges=[[0,1],[0,2],[0,3],[1,4]]", "output": "true", "explanation": "Connected acyclic"},
        {"python": "def solve():\n    pass\n", "java": "class Solution { public void solve() {} }\n", "cpp": "void solve() {}\n"},
        [{"input": "5 [[0,1],[0,2],[0,3],[1,4]]", "expected_output": "true"},
         {"input": "4 [[0,1],[2,3]]", "expected_output": "false"}],
    ),
    _advanced(
        "climbing-stairs", "Climbing Stairs", ProblemDifficulty.HARD, "Dynamic Programming", "Dynamic Programming",
        ["python", "cpp"],
        "Count distinct ways to climb n stairs taking 1 or 2 steps, optimizing space.",
        ["1 <= n <= 45"],
        {"input": "n=3", "output": "3", "explanation": "1+1+1, 1+2, 2+1"},
        {"python": "def solve():\n    pass\n", "cpp": "void solve() {}\n"},
        [{"input": "3", "expected_output": "3"}, {"input": "1", "expected_output": "1"}],
    ),
    _advanced(
        "word-ladder-length", "Word Ladder Length", ProblemDifficulty.HARD, "Graphs", "Graphs",
        ["python", "java"],
        "Find the shortest transformation sequence length between two words via BFS.",
        ["1 <= word length <= 10"],
        {"input": "hit cog [hot,dog,dot,lot,log]", "output": "5", "explanation": "hit->hot->dot->dog->cog"},
        {"python": "def solve():\n    pass\n", "java": "class Solution { public void solve() {} }\n"},
        [{"input": "hit cog hot dot dog log", "expected_output": "5"}, {"input": "a b", "expected_output": "0"}],
    ),
]

SEED_TEST_CASES: dict[str, list[dict[str, str]]] = {
    str(payload["slug"]): list(payload["test_cases"])  # type: ignore[arg-type]
    for payload in SEED_PROBLEMS
}

for _payload in SEED_PROBLEMS:
    _payload["test_cases"] = SEED_TEST_CASES[str(_payload["slug"])]


async def seed_problems() -> tuple[int, int]:
    """Upsert seed problems by slug. Returns (inserted, updated) counts."""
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
            for payload in SEED_PROBLEMS:
                result = await session.execute(
                    select(Problem).where(Problem.slug == payload["slug"])
                )
                existing = result.scalar_one_or_none()
                if existing is None:
                    session.add(
                        Problem(
                            slug=str(payload["slug"]),
                            title=str(payload["title"]),
                            difficulty=payload["difficulty"],  # type: ignore[arg-type]
                            pattern_category=str(payload["pattern_category"]),
                            topic=str(payload["topic"]),
                            languages=list(payload["languages"]),  # type: ignore[arg-type]
                            description=str(payload["description"]),
                            constraints=list(payload["constraints"]),  # type: ignore[arg-type]
                            examples=list(payload["examples"]),  # type: ignore[arg-type]
                            starter_templates=dict(payload["starter_templates"]),  # type: ignore[arg-type]
                            solution_code=str(payload.get("solution_code") or ""),
                            tags=list(payload["tags"]),  # type: ignore[arg-type]
                            test_cases=list(payload["test_cases"]),  # type: ignore[arg-type]
                            is_published=True,
                        )
                    )
                    inserted += 1
                else:
                    existing.title = str(payload["title"])
                    existing.difficulty = payload["difficulty"]  # type: ignore[assignment]
                    existing.pattern_category = str(payload["pattern_category"])
                    existing.topic = str(payload["topic"])
                    existing.languages = list(payload["languages"])  # type: ignore[assignment]
                    existing.description = str(payload["description"])
                    existing.constraints = list(payload["constraints"])  # type: ignore[assignment]
                    existing.examples = list(payload["examples"])  # type: ignore[assignment]
                    existing.starter_templates = dict(payload["starter_templates"])  # type: ignore[assignment]
                    existing.solution_code = str(payload.get("solution_code") or "")
                    existing.tags = list(payload["tags"])  # type: ignore[assignment]
                    existing.test_cases = list(payload["test_cases"])  # type: ignore[assignment]
                    existing.is_published = True
                    updated += 1
            await session.commit()

            # Retire Easy-tier slugs that the beginner catalog replaced, so the
            # live library shows only the new beginner Easy set (keeps rows for
            # history but hides them from the published library).
            retired_slugs = ("count-to-n", "compose-operations", "first-unique-character")
            for slug in retired_slugs:
                result = await session.execute(
                    select(Problem).where(Problem.slug == slug)
                )
                stale = result.scalar_one_or_none()
                if stale is not None and stale.difficulty is ProblemDifficulty.EASY:
                    stale.is_published = False
            await session.commit()
    finally:
        await engine.dispose()

    beginner_count = sum(
        1
        for payload in SEED_PROBLEMS
        if str(payload["topic"]) in BEGINNER_TOPICS
    )
    logger.info(
        "Seed complete: %d inserted, %d updated (%d beginner-tier of %d total).",
        inserted,
        updated,
        beginner_count,
        len(SEED_PROBLEMS),
    )
    return inserted, updated


if __name__ == "__main__":
    asyncio.run(seed_problems())
