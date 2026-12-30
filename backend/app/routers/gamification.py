"""Gamification router: leaderboard, achievements, title equipping."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.gamification import (
    AchievementListResponse,
    EquipTitleRequest,
    EquipTitleResponse,
    LeaderboardResponse,
)
from app.services.gamification_service import GamificationService

router = APIRouter(prefix="/gamification", tags=["gamification"])


@router.get("/leaderboard", response_model=LeaderboardResponse, status_code=status.HTTP_200_OK)
async def get_leaderboard(
    timeframe: str = Query(default="all_time", pattern="^(all_time|weekly)$"),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LeaderboardResponse:
    service = GamificationService(db)
    return await service.get_leaderboard(current_user, timeframe=timeframe, limit=limit)


@router.get("/achievements", response_model=AchievementListResponse, status_code=status.HTTP_200_OK)
async def get_achievements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AchievementListResponse:
    service = GamificationService(db)
    return await service.get_achievements(current_user)


@router.patch(
    "/profile/title",
    response_model=EquipTitleResponse,
    status_code=status.HTTP_200_OK,
)
async def equip_title(
    payload: EquipTitleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EquipTitleResponse:
    service = GamificationService(db)
    return await service.equip_title(current_user, payload)
