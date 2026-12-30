"""Logic Escape Room router exposing /api/v1/escape-room endpoints."""

from __future__ import annotations

from typing import Union

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.escape_room import (
    EscapeVictoryResponse,
    GuideRequest,
    GuideResponse,
    HintRequest,
    HintResponse,
    Room1Request,
    Room2Request,
    Room3Request,
    Room4Request,
    Room5SubmitRequest,
    RoomResultResponse,
    SessionProgressResponse,
    WorldListResponse,
)
from app.services.escape_room_service import EscapeRoomService

router = APIRouter(prefix="/escape-room", tags=["escape-room"])


@router.get("/worlds", response_model=WorldListResponse, status_code=status.HTTP_200_OK)
async def list_worlds(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorldListResponse:
    service = EscapeRoomService(db)
    return await service.list_worlds(current_user)


@router.post(
    "/worlds/{world_id}/start",
    response_model=SessionProgressResponse,
    status_code=status.HTTP_200_OK,
)
async def start_escape_room(
    world_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionProgressResponse:
    service = EscapeRoomService(db)
    return await service.start_or_resume(current_user, world_id)


@router.get(
    "/sessions/{session_id}",
    response_model=SessionProgressResponse,
    status_code=status.HTTP_200_OK,
)
async def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionProgressResponse:
    service = EscapeRoomService(db)
    return await service.get_progress(current_user, session_id)


@router.post(
    "/sessions/{session_id}/room/1",
    response_model=RoomResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_room1(
    session_id: int,
    payload: Room1Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoomResultResponse:
    service = EscapeRoomService(db)
    return await service.submit_room1(current_user, session_id, payload)


@router.post(
    "/sessions/{session_id}/room/2",
    response_model=RoomResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_room2(
    session_id: int,
    payload: Room2Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoomResultResponse:
    service = EscapeRoomService(db)
    return await service.submit_room2(current_user, session_id, payload)


@router.post(
    "/sessions/{session_id}/room/3",
    response_model=RoomResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_room3(
    session_id: int,
    payload: Room3Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoomResultResponse:
    service = EscapeRoomService(db)
    return await service.submit_room3(current_user, session_id, payload)


@router.post(
    "/sessions/{session_id}/room/4",
    response_model=RoomResultResponse,
    status_code=status.HTTP_200_OK,
)
async def submit_room4(
    session_id: int,
    payload: Room4Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoomResultResponse:
    service = EscapeRoomService(db)
    return await service.submit_room4(current_user, session_id, payload)


@router.post(
    "/sessions/{session_id}/room/5/submit",
    response_model=Union[EscapeVictoryResponse, RoomResultResponse],
    status_code=status.HTTP_200_OK,
)
async def submit_room5(
    session_id: int,
    payload: Room5SubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Union[EscapeVictoryResponse, RoomResultResponse]:
    service = EscapeRoomService(db)
    return await service.submit_room5(current_user, session_id, payload)


@router.post("/sessions/{session_id}/hint", response_model=HintResponse, status_code=status.HTTP_200_OK)
async def use_hint(
    session_id: int,
    payload: HintRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HintResponse:
    service = EscapeRoomService(db)
    return await service.use_hint(current_user, session_id, payload)


@router.post("/sessions/{session_id}/guide", response_model=GuideResponse, status_code=status.HTTP_200_OK)
async def guide_chat(
    session_id: int,
    payload: GuideRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GuideResponse:
    service = EscapeRoomService(db)
    return await service.guide_turn(current_user, session_id, payload)
