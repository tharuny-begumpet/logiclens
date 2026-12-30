"""Mentor Panel router (gated to mentor+admin roles)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_role
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.mentor import StudentDetailResponse, StudentListResponse
from app.services.mentor_service import MentorService

router = APIRouter(prefix="/mentor", tags=["mentor"])


@router.get("/students", response_model=StudentListResponse, status_code=status.HTTP_200_OK)
async def list_students(
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(require_role(UserRole.MENTOR, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> StudentListResponse:
    service = MentorService(db)
    return await service.list_students(search)


@router.get(
    "/students/{student_id}",
    response_model=StudentDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_student_detail(
    student_id: int,
    current_user: User = Depends(require_role(UserRole.MENTOR, UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> StudentDetailResponse:
    service = MentorService(db)
    return await service.get_student_detail(student_id)
