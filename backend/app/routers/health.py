"""Minimal health check router for Module 1 verification."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check(
    check_db: bool = Query(default=False, description="Optionally verify MySQL connectivity."),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Return service status and optionally ping the configured MySQL database."""
    payload: dict[str, str] = {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }
    if check_db:
        try:
            await db.execute(text("SELECT 1"))
            payload["database"] = "ok"
        except (SQLAlchemyError, OSError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"status": "error", "database": "unavailable"},
            ) from exc
    return payload
