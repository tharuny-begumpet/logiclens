"""Problem library service powering listing, filtering, and detail summaries."""

from __future__ import annotations

import math

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ensure_utc
from app.models.enums import ProblemDifficulty, ProblemStatus, ProgrammingLanguage
from app.models.user import User
from app.repositories.problem_repository import ProblemRepository
from app.schemas.problems import (
    AttemptSummary,
    PaginatedProblemsResponse,
    ProblemDetailResponse,
    ProblemListItem,
)


def _languages_list(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


def _status_value(status_row) -> str:
    return status_row.status.value if status_row is not None else ProblemStatus.UNSOLVED.value


class ProblemService:
    """Read-oriented service for the interactive problem library."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProblemRepository(db)

    async def list_problems(
        self,
        user: User,
        *,
        language: ProgrammingLanguage | None = None,
        difficulty: ProblemDifficulty | None = None,
        topic: str | None = None,
        pattern: str | None = None,
        status_filter: ProblemStatus | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 12,
    ) -> PaginatedProblemsResponse:
        offset = (page - 1) * page_size
        rows, total = await self.repo.list_problems(
            user_id=user.id,
            language=language,
            difficulty=difficulty,
            topic=topic,
            pattern=pattern,
            status_filter=status_filter,
            search=search,
            offset=offset,
            limit=page_size,
        )
        items = [
            ProblemListItem(
                id=problem.id,
                slug=problem.slug,
                title=problem.title,
                difficulty=problem.difficulty.value,
                pattern_category=problem.pattern_category,
                topic=problem.topic,
                languages=_languages_list(problem.languages),
                tags=_languages_list(problem.tags),
                is_custom=bool(problem.is_custom),
                status=_status_value(status_row),
            )
            for problem, status_row in rows
        ]
        total_pages = math.ceil(total / page_size) if total else 0
        return PaginatedProblemsResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_data=total > 0,
        )

    async def get_problem(self, user: User, problem_id: int) -> ProblemDetailResponse:
        problem = await self.repo.get_problem_by_id(problem_id, owner_id=user.id)
        if problem is None or not (
            problem.is_published
            or (problem.is_custom and problem.created_by == user.id)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Problem not found.",
            )

        status_row = await self.repo.get_user_status(user.id, problem_id)
        replays = await self.repo.get_replays_for_problem(user.id, problem_id)

        hints_total = sum(int(replay.hints_used or 0) for replay in replays)
        best_stage = max((int(replay.stage_reached or 0) for replay in replays), default=0) or None
        last_attempt = max(
            (ensure_utc(replay.updated_at) for replay in replays),
            default=None,
        )
        attempt_summary = AttemptSummary(
            attempts_count=len(replays),
            hints_used_total=hints_total,
            best_stage_reached=best_stage,
            last_attempt_at=last_attempt,
        )

        constraints_raw = problem.constraints if isinstance(problem.constraints, list) else []
        examples_raw = problem.examples if isinstance(problem.examples, list) else []
        examples = [dict(item) for item in examples_raw if isinstance(item, dict)]

        return ProblemDetailResponse(
            id=problem.id,
            slug=problem.slug,
            title=problem.title,
            difficulty=problem.difficulty.value,
            pattern_category=problem.pattern_category,
            topic=problem.topic,
            languages=_languages_list(problem.languages),
            description=problem.description,
            constraints=[str(item) for item in constraints_raw],
            examples=examples,
            tags=_languages_list(problem.tags),
            is_custom=bool(problem.is_custom),
            has_solution=bool(problem.solution_code),
            status=_status_value(status_row),
            attempt_summary=attempt_summary,
        )
