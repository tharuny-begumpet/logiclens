"""AI Mock Interview router exposing /api/v1/interviews endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.interview import (
    InterviewDetailResponse,
    InterviewListResponse,
    InterviewStartRequest,
    InterviewTurnRequest,
    InterviewTurnResponse,
)
from app.services.interview_service import InterviewService

router = APIRouter(prefix="/interviews", tags=["interviews"])


@router.post("", response_model=InterviewDetailResponse, status_code=status.HTTP_201_CREATED)
async def start_interview(
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewDetailResponse:
    service = InterviewService(db)
    return await service.start(current_user, payload)


@router.post(
    "/{session_id}/turn",
    response_model=InterviewTurnResponse,
    status_code=status.HTTP_200_OK,
)
async def send_interview_turn(
    session_id: int,
    payload: InterviewTurnRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewTurnResponse:
    service = InterviewService(db)
    return await service.turn(current_user, session_id, payload)


@router.post(
    "/{session_id}/finish",
    response_model=InterviewDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def finish_interview(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewDetailResponse:
    service = InterviewService(db)
    return await service.finish(current_user, session_id)


@router.get("", response_model=InterviewListResponse, status_code=status.HTTP_200_OK)
async def list_interviews(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewListResponse:
    service = InterviewService(db)
    return await service.list_sessions(current_user)


@router.get(
    "/{session_id}",
    response_model=InterviewDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_interview(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewDetailResponse:
    service = InterviewService(db)
    return await service.get_detail(current_user, session_id)
