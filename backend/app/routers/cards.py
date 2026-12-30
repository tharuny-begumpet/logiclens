"""Collectible Logic Cards router exposing /api/v1/cards endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.reflections import LogicCardDetailResponse, LogicCardListResponse
from app.services.card_service import CardService

router = APIRouter(prefix="/cards", tags=["cards"])


@router.get("", response_model=LogicCardListResponse, status_code=status.HTTP_200_OK)
async def list_logic_cards(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LogicCardListResponse:
    service = CardService(db)
    return await service.list_cards(current_user)


@router.get(
    "/{card_id}",
    response_model=LogicCardDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_logic_card(
    card_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LogicCardDetailResponse:
    service = CardService(db)
    return await service.get_card(current_user, card_id)
