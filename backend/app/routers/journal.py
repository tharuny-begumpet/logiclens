"""Logic Journal router exposing /api/v1/journal endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.reflections import (
    JournalCreateRequest,
    JournalEntryItem,
    JournalListResponse,
    JournalUpdateRequest,
)
from app.services.journal_service import JournalService

router = APIRouter(prefix="/journal", tags=["journal"])


@router.post("", response_model=JournalEntryItem, status_code=status.HTTP_201_CREATED)
async def create_journal_entry(
    payload: JournalCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JournalEntryItem:
    service = JournalService(db)
    return await service.create_entry(current_user, payload)


@router.get("", response_model=JournalListResponse, status_code=status.HTTP_200_OK)
async def list_journal_entries(
    topic: str | None = Query(default=None, max_length=100),
    pattern: str | None = Query(default=None, max_length=100),
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JournalListResponse:
    service = JournalService(db)
    return await service.list_entries(
        current_user,
        topic=topic,
        pattern=pattern,
        search=search,
    )


@router.patch(
    "/{entry_id}",
    response_model=JournalEntryItem,
    status_code=status.HTTP_200_OK,
)
async def update_journal_entry(
    entry_id: int,
    payload: JournalUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JournalEntryItem:
    service = JournalService(db)
    return await service.update_entry(current_user, entry_id, payload)


@router.delete(
    "/{entry_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_journal_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    service = JournalService(db)
    await service.delete_entry(current_user, entry_id)
    return MessageResponse(message="Journal entry deleted successfully.")
