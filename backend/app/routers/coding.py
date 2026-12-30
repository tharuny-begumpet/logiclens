"""Coding Workspace router exposing /api/v1/coding endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.coding import (
    CodeItemCreateRequest,
    CodeItemResponse,
    CodeItemListResponse,
    CustomProblemCreateRequest,
    CustomProblemCreateResponse,
    DebugAnalyzeRequest,
    DebugAnalyzeResponse,
    DebugExplainRequest,
    DebugExplainResponse,
    DebugHintRequest,
    DebugHintResponse,
    DebugRunRequest,
    DebugVisualizeRequest,
    DebugVisualizeResponse,
    MentorRequest,
    MentorResponse,
    SolutionRevealResponse,
)
from app.schemas.workspace import ExecutionResultResponse
from app.services.coding_debug_service import CodingDebugService
from app.services.coding_service import CodingService

router = APIRouter(prefix="/coding", tags=["coding"])


@router.post(
    "/custom-problem",
    response_model=CustomProblemCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_custom_problem(
    payload: CustomProblemCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CustomProblemCreateResponse:
    service = CodingService(db)
    return await service.create_custom_problem(current_user, payload)


@router.get(
    "/problems/{problem_id}/solution",
    response_model=SolutionRevealResponse,
    status_code=status.HTTP_200_OK,
)
async def reveal_solution(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SolutionRevealResponse:
    service = CodingService(db)
    return await service.reveal_solution(current_user, problem_id)


@router.post(
    "/debug/analyze",
    response_model=DebugAnalyzeResponse,
    status_code=status.HTTP_200_OK,
)
async def debug_analyze(
    payload: DebugAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DebugAnalyzeResponse:
    service = CodingDebugService(db)
    return await service.analyze(payload)


@router.post(
    "/debug/hint",
    response_model=DebugHintResponse,
    status_code=status.HTTP_200_OK,
)
async def debug_hint(
    payload: DebugHintRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DebugHintResponse:
    service = CodingDebugService(db)
    return await service.hint(payload)


@router.post(
    "/debug/explain",
    response_model=DebugExplainResponse,
    status_code=status.HTTP_200_OK,
)
async def debug_explain(
    payload: DebugExplainRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DebugExplainResponse:
    service = CodingDebugService(db)
    return await service.explain(payload)


@router.post(
    "/debug/run",
    response_model=ExecutionResultResponse,
    status_code=status.HTTP_200_OK,
)
async def debug_run(
    payload: DebugRunRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExecutionResultResponse:
    service = CodingDebugService(db)
    return await service.run(payload)


@router.post(
    "/debug/visualize",
    response_model=DebugVisualizeResponse,
    status_code=status.HTTP_200_OK,
)
async def debug_visualize(
    payload: DebugVisualizeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DebugVisualizeResponse:
    service = CodingDebugService(db)
    return await service.visualize(payload)


@router.post(
    "/mentor",
    response_model=MentorResponse,
    status_code=status.HTTP_200_OK,
)
async def coding_mentor(
    payload: MentorRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MentorResponse:
    service = CodingService(db)
    return await service.build_mentor_response(current_user, payload)


@router.get(
    "/library",
    response_model=CodeItemListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_library(
    kind: str | None = Query(default=None, pattern="^(bookmark|solution)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeItemListResponse:
    service = CodingService(db)
    items = await service.list_library(current_user, kind)
    return CodeItemListResponse(items=items, has_data=bool(items))


@router.post(
    "/library",
    response_model=CodeItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_library_item(
    payload: CodeItemCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeItemResponse:
    service = CodingService(db)
    return await service.create_library_item(current_user, payload)


@router.delete(
    "/library/{item_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_library_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    service = CodingService(db)
    await service.delete_library_item(current_user, item_id)
    return MessageResponse(message="Saved item deleted successfully.")
