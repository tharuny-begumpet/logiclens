"""Weekly AI Progress Report router exposing /api/v1/reports/weekly endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.report import WeeklyReportListResponse, WeeklyReportResponse
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "/weekly/generate",
    response_model=WeeklyReportResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_weekly_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WeeklyReportResponse:
    service = ReportService(db)
    return await service.generate(current_user)


@router.get(
    "/weekly/latest",
    response_model=WeeklyReportResponse,
    status_code=status.HTTP_200_OK,
)
async def get_latest_weekly_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WeeklyReportResponse:
    service = ReportService(db)
    return await service.latest(current_user)


@router.get(
    "/weekly",
    response_model=WeeklyReportListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_weekly_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WeeklyReportListResponse:
    service = ReportService(db)
    return await service.list_reports(current_user)
