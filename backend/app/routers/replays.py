"""Logic Replay router exposing /api/v1/replays endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.reflections import (
    ReplayDetailResponse,
    ReplayGenerateRequest,
    ReplayListResponse,
)
from app.services.replay_service import ReplayService

router = APIRouter(prefix="/replays", tags=["replays"])


@router.post(
    "/problems/{problem_id}/generate",
    response_model=ReplayDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_logic_replay(
    problem_id: int,
    payload: ReplayGenerateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReplayDetailResponse:
    service = ReplayService(db)
    note = payload.note if payload is not None else None
    return await service.generate_for_problem(current_user, problem_id, note)


@router.get("", response_model=ReplayListResponse, status_code=status.HTTP_200_OK)
async def list_logic_replays(
    problem_id: int | None = Query(default=None),
    pattern: str | None = Query(default=None, max_length=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReplayListResponse:
    service = ReplayService(db)
    return await service.list_replays(current_user, problem_id=problem_id, pattern=pattern)


@router.get(
    "/{replay_id}",
    response_model=ReplayDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_logic_replay(
    replay_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReplayDetailResponse:
    service = ReplayService(db)
    return await service.get_replay_detail(current_user, replay_id)
