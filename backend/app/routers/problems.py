"""Problem library router exposing /api/v1/problems endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.enums import ProblemDifficulty, ProblemStatus, ProgrammingLanguage
from app.models.user import User
from app.schemas.problems import PaginatedProblemsResponse, ProblemDetailResponse
from app.services.problem_service import ProblemService

router = APIRouter(prefix="/problems", tags=["problems"])


@router.get("", response_model=PaginatedProblemsResponse, status_code=http_status.HTTP_200_OK)
async def list_problems(
    language: ProgrammingLanguage | None = Query(default=None),
    difficulty: ProblemDifficulty | None = Query(default=None),
    topic: str | None = Query(default=None, max_length=100),
    pattern: str | None = Query(default=None, max_length=100),
    status: ProblemStatus | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedProblemsResponse:
    service = ProblemService(db)
    return await service.list_problems(
        current_user,
        language=language,
        difficulty=difficulty,
        topic=topic,
        pattern=pattern,
        status_filter=status,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{problem_id}",
    response_model=ProblemDetailResponse,
    status_code=http_status.HTTP_200_OK,
)
async def get_problem(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProblemDetailResponse:
    service = ProblemService(db)
    return await service.get_problem(current_user, problem_id)
