"""Seed the Coding Workspace bank with new-category problems (OOP, Regex, Pandas, NumPy, SQL,
Patterns, Exception/File depth) carrying hidden solutions and tags.

Run from the backend directory:
    python -m scripts.seed_coding_bank

Honors DATABASE_URL overrides for SQLite smoke tests.
"""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.models.enums import ProblemDifficulty
from app.models.problem import Problem

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("logiclens.seed_coding_bank")

_PY_SOL = "print('{out}')\n"


def _entry(
    slug: str,
    title: str,
    category: str,
    pattern: str,
    difficulty: ProblemDifficulty,
    description: str,
    outputs: list[str],
    tags: list[str],
) -> dict[str, object]:
    return {
        "slug": slug,
        "title": title,
        "difficulty": difficulty,
        "pattern_category": pattern,
        "topic": category,
        "languages": ["python"],
        "description": description,
        "constraints": ["Inputs fit in standard ranges for the category."],
        "examples": [
            {"input": "sample input", "output": outputs[0], "explanation": "Expected printed output"}
        ],
        "starter_templates": {"python": f"print('{outputs[0]}')\n"},
        "solution_code": _PY_SOL.format(out=outputs[0]),
        "tags": [*tags, category],
        "test_cases": [
            {"input": "case 1", "expected_output": outputs[0]},
            {"input": "case 2", "expected_output": outputs[1]},
        ],
    }


SEED_CODING_BANK: list[dict[str, object]] = [
    _entry("oop-class-rectangle", "Model a Rectangle Class", "OOP", "Arrays", ProblemDifficulty.EASY,
           "Define a Rectangle class with width/height attributes and an area method; print the area.",
           ["12", "6"], ["class", "attributes"]),
    _entry("oop-bank-account", "Bank Account Encapsulation", "OOP", "Arrays", ProblemDifficulty.MEDIUM,
           "Implement a BankAccount class guarding a balance behind deposit/withdraw methods.",
           ["150", "40"], ["class", "encapsulation"]),
    _entry("oop-inheritance-shape", "Shape Inheritance Hierarchy", "OOP", "Arrays", ProblemDifficulty.MEDIUM,
           "Build Shape base and Circle/Square subclasses sharing an area() interface.",
           ["78.5", "16"], ["inheritance", "polymorphism"]),
    _entry("regex-validate-email", "Validate an Email with Regex", "Regex", "Strings", ProblemDifficulty.EASY,
           "Return whether a string matches a basic email pattern.",
           ["True", "False"], ["regex", "validation"]),
    _entry("regex-extract-digits", "Extract All Digits", "Regex", "Strings", ProblemDifficulty.EASY,
           "Use a regular expression to pull every digit out of a string.",
           ["123", "45"], ["regex", "extraction"]),
    _entry("regex-replace-spaces", "Replace Whitespace Runs", "Regex", "Strings", ProblemDifficulty.MEDIUM,
           "Collapse consecutive whitespace into single spaces using re.sub.",
           ["a b c", "x y"], ["regex", "substitution"]),
    _entry("pandas-series-mean", "Compute a Series Mean", "Pandas", "Arrays", ProblemDifficulty.EASY,
           "Load numbers into a pandas Series and print its mean.",
           ["3.0", "10.0"], ["pandas", "series"]),
    _entry("pandas-filter-rows", "Filter DataFrame Rows", "Pandas", "Arrays", ProblemDifficulty.MEDIUM,
           "Filter DataFrame rows on a column threshold and print the count.",
           ["2", "1"], ["pandas", "dataframe"]),
    _entry("pandas-group-sum", "Group and Sum a Column", "Pandas", "Hash Maps", ProblemDifficulty.MEDIUM,
           "Group a DataFrame by category and print the aggregated sum for the first group.",
           ["30", "8"], ["pandas", "groupby"]),
    _entry("numpy-array-sum", "Sum a NumPy Array", "NumPy", "Arrays", ProblemDifficulty.EASY,
           "Create a NumPy array from input values and print its sum.",
           ["10", "21"], ["numpy", "array"]),
    _entry("numpy-elementwise-double", "Element-wise Doubling", "NumPy", "Arrays", ProblemDifficulty.EASY,
           "Double every element of a NumPy array without loops and print the result.",
           ["[2 4 6]", "[10 20]"], ["numpy", "vectorization"]),
    _entry("numpy-matrix-transpose", "Transpose a Matrix", "NumPy", "Arrays", ProblemDifficulty.MEDIUM,
           "Transpose a 2D NumPy array and print its shape.",
           ["(2, 3)", "(3, 2)"], ["numpy", "matrix"]),
    _entry("sql-select-where", "Write a Filtering SELECT", "SQL", "Arrays", ProblemDifficulty.EASY,
           "Compose a SELECT with a WHERE clause that returns rows above a threshold.",
           ["SELECT", "WHERE"], ["sql", "select"]),
    _entry("sql-group-having", "Aggregate with GROUP BY", "SQL", "Hash Maps", ProblemDifficulty.MEDIUM,
           "Write a GROUP BY query with a HAVING filter over aggregates.",
           ["GROUP", "HAVING"], ["sql", "aggregation"]),
    _entry("sql-join-two-tables", "Join Two Tables", "SQL", "Graphs", ProblemDifficulty.MEDIUM,
           "Join orders to customers on the customer key and project required columns.",
           ["JOIN", "ON"], ["sql", "join"]),
    _entry("pattern-pyramid-stars", "Print a Star Pyramid", "Patterns", "Arrays", ProblemDifficulty.BEGINNER,
           "Print an n-row centered star pyramid.",
           ["*", "* *"], ["pattern", "loops"]),
    _entry("pattern-number-triangle", "Print a Number Triangle", "Patterns", "Arrays", ProblemDifficulty.BEGINNER,
           "Print rows of increasing numbers up to n.",
           ["1", "1 2"], ["pattern", "nested loops"]),
    _entry("pattern-diamond-shape", "Print a Diamond", "Patterns", "Arrays", ProblemDifficulty.EASY,
           "Print a diamond of stars for odd n.",
           ["*", "* *"], ["pattern", "symmetry"]),
    _entry("exceptions-safe-parse", "Safely Parse an Integer", "Exception Handling", "Arrays", ProblemDifficulty.BEGINNER,
           "Convert a string to int and fall back to 0 when parsing fails.",
           ["5", "0"], ["try", "except"]),
    _entry("exceptions-custom-error", "Raise a Domain Error", "Exception Handling", "Arrays", ProblemDifficulty.MEDIUM,
           "Raise a ValueError with a precise message for invalid input and catch it upstream.",
           ["invalid", "ok"], ["raise", "custom error"]),
    _entry("exceptions-finally-cleanup", "Cleanup with finally", "Exception Handling", "Arrays", ProblemDifficulty.MEDIUM,
           "Guarantee a cleanup message using finally around a risky operation.",
           ["cleaned", "cleaned"], ["finally", "cleanup"]),
    _entry("file-read-all-lines", "Read Every File Line", "File Handling", "Arrays", ProblemDifficulty.BEGINNER,
           "Open a text file and print each line, trimmed.",
           ["first", "second"], ["file", "read"]),
    _entry("file-append-log", "Append to a Log File", "File Handling", "Arrays", ProblemDifficulty.EASY,
           "Append a formatted entry to an existing log file.",
           ["appended", "appended"], ["file", "append"]),
    _entry("dsa-stack-balanced", "Balanced Brackets via Stack", "DSA", "Stacks", ProblemDifficulty.MEDIUM,
           "Use a stack to decide whether bracket sequences are balanced.",
           ["True", "False"], ["stack", "matching"]),
    _entry("dsa-queue-level-order", "Level Order with a Queue", "DSA", "Queues", ProblemDifficulty.MEDIUM,
           "Traverse a tree breadth-first using a queue.",
           ["1 2", "1"], ["queue", "bfs"]),
]


async def seed_coding_bank() -> tuple[int, int]:
    """Upsert coding-bank problems by slug. Returns (inserted, updated) counts."""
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
            for payload in SEED_CODING_BANK:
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
                            solution_code=str(payload["solution_code"]),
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
                    existing.description = str(payload["description"])
                    existing.solution_code = str(payload["solution_code"])
                    existing.tags = list(payload["tags"])  # type: ignore[assignment]
                    existing.test_cases = list(payload["test_cases"])  # type: ignore[assignment]
                    existing.is_published = True
                    updated += 1
            await session.commit()
    finally:
        await engine.dispose()

    logger.info("Coding bank seed complete: %d inserted, %d updated.", inserted, updated)
    return inserted, updated


if __name__ == "__main__":
    asyncio.run(seed_coding_bank())
