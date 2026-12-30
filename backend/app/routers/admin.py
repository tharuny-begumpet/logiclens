"""Admin Panel router (gated to admin role only)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import require_role
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.admin import (
    AchievementCreateRequest,
    AchievementUpdateRequest,
    PlatformOverview,
    ProblemCreateRequest,
    ProblemUpdateRequest,
    RoleUpdateRequest,
    UserAdminItem,
    UserListResponse,
)
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview", response_model=PlatformOverview, status_code=status.HTTP_200_OK)
async def admin_overview(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> PlatformOverview:
    service = AdminService(db)
    return await service.get_overview()


@router.get("/users", response_model=UserListResponse, status_code=status.HTTP_200_OK)
async def admin_list_users(
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    service = AdminService(db)
    return await service.list_users(search)


@router.patch(
    "/users/{user_id}/role",
    response_model=UserAdminItem,
    status_code=status.HTTP_200_OK,
)
async def admin_update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> UserAdminItem:
    service = AdminService(db)
    return await service.update_role(user_id, payload)


@router.post("/problems", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
async def admin_create_problem(
    payload: ProblemCreateRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    service = AdminService(db)
    return await service.create_problem(payload)


@router.patch(
    "/problems/{problem_id}",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def admin_update_problem(
    problem_id: int,
    payload: ProblemUpdateRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    service = AdminService(db)
    return await service.update_problem(problem_id, payload)


@router.delete(
    "/problems/{problem_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def admin_delete_problem(
    problem_id: int,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> None:
    service = AdminService(db)
    await service.delete_problem(problem_id)


@router.post(
    "/achievements",
    response_model=dict[str, Any],
    status_code=status.HTTP_201_CREATED,
)
async def admin_create_achievement(
    payload: AchievementCreateRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    service = AdminService(db)
    return await service.create_achievement(payload)


@router.patch(
    "/achievements/{achievement_id}",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def admin_update_achievement(
    achievement_id: int,
    payload: AchievementUpdateRequest,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    service = AdminService(db)
    return await service.update_achievement(achievement_id, payload)
