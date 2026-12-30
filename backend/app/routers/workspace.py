"""3-stage workspace router exposing /api/v1/workspace endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.workspace import (
    CoachMessageRequest,
    CoachTurnResponse,
    ExplainRequest,
    ExplainScorecardResponse,
    ExecutionResultResponse,
    PersonaUpdateRequest,
    RunCodeRequest,
    Stage1SubmitRequest,
    Stage2SubmitRequest,
    Stage2ValidationResponse,
    SubmitRequest,
    SubmitResultResponse,
    SocraticFeedbackResponse,
    UnderstandResultResponse,
    UnderstandSubmitRequest,
    WorkspaceHintRequest,
    WorkspaceHintResponse,
    WorkspaceSessionResponse,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get(
    "/problems/{problem_id}/session",
    response_model=WorkspaceSessionResponse,
    status_code=status.HTTP_200_OK,
)
async def get_workspace_session(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceSessionResponse:
    service = WorkspaceService(db)
    return await service.get_or_initialize_session(current_user, problem_id)


@router.post(
    "/problems/{problem_id}/understand",
    response_model=UnderstandResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_workspace_understand(
    problem_id: int,
    payload: UnderstandSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UnderstandResultResponse:
    service = WorkspaceService(db)
    return await service.submit_understand(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/hint",
    response_model=WorkspaceHintResponse,
    status_code=status.HTTP_200_OK,
)
async def request_workspace_hint(
    problem_id: int,
    payload: WorkspaceHintRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceHintResponse:
    service = WorkspaceService(db)
    stage = payload.stage if payload is not None else None
    level = payload.level if payload is not None else None
    return await service.use_workspace_hint(current_user, problem_id, stage, level)


@router.patch(
    "/problems/{problem_id}/persona",
    response_model=WorkspaceSessionResponse,
    status_code=status.HTTP_200_OK,
)
async def update_workspace_persona(
    problem_id: int,
    payload: PersonaUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceSessionResponse:
    service = WorkspaceService(db)
    return await service.update_persona(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/stage1",
    response_model=SocraticFeedbackResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_workspace_stage1(
    problem_id: int,
    payload: Stage1SubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SocraticFeedbackResponse:
    service = WorkspaceService(db)
    return await service.submit_stage1(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/explain",
    response_model=ExplainScorecardResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_workspace_explain(
    problem_id: int,
    payload: ExplainRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExplainScorecardResponse:
    service = WorkspaceService(db)
    return await service.submit_explain(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/stage2",
    response_model=Stage2ValidationResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_workspace_stage2(
    problem_id: int,
    payload: Stage2SubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Stage2ValidationResponse:
    service = WorkspaceService(db)
    return await service.submit_stage2(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/coach",
    response_model=CoachTurnResponse,
    status_code=status.HTTP_200_OK,
)
async def send_workspace_coach_message(
    problem_id: int,
    payload: CoachMessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CoachTurnResponse:
    service = WorkspaceService(db)
    return await service.coach_turn(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/run",
    response_model=ExecutionResultResponse,
    status_code=status.HTTP_200_OK,
)
async def run_workspace_code(
    problem_id: int,
    payload: RunCodeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExecutionResultResponse:
    service = WorkspaceService(db)
    return await service.run_code(current_user, problem_id, payload)


@router.post(
    "/problems/{problem_id}/submit",
    response_model=SubmitResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_workspace_code(
    problem_id: int,
    payload: SubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubmitResultResponse:
    service = WorkspaceService(db)
    return await service.submit_code(current_user, problem_id, payload)
