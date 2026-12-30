"""Revision Mode router exposing /api/v1/revision."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.problems import RevisionQueueResponse
from app.services.revision_service import RevisionService

router = APIRouter(prefix="/revision", tags=["revision"])


@router.get("", response_model=RevisionQueueResponse, status_code=status.HTTP_200_OK)
async def get_revision_queue(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RevisionQueueResponse:
    service = RevisionService(db)
    return await service.get_revision_queue(current_user)
