"""Dashboard analytics router exposing /api/v1/dashboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import (
    DashboardProgressResponse,
    DashboardSummaryResponse,
    LogicDnaResponse,
    PatternMasteryResponse,
    ProgressRange,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse, status_code=status.HTTP_200_OK)
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardSummaryResponse:
    service = DashboardService(db)
    return await service.get_summary(current_user)


@router.get("/logic-dna", response_model=LogicDnaResponse, status_code=status.HTTP_200_OK)
async def get_logic_dna(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> LogicDnaResponse:
    service = DashboardService(db)
    return await service.get_logic_dna(current_user)


@router.get(
    "/pattern-mastery",
    response_model=PatternMasteryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_pattern_mastery(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PatternMasteryResponse:
    service = DashboardService(db)
    return await service.get_pattern_mastery(current_user)


@router.get("/progress", response_model=DashboardProgressResponse, status_code=status.HTTP_200_OK)
async def get_dashboard_progress(
    range_key: ProgressRange = Query(default="7d", alias="range"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardProgressResponse:
    service = DashboardService(db)
    return await service.get_progress(current_user, range_key=range_key)
