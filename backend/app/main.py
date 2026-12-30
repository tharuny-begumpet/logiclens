"""FastAPI application entrypoint with CORS and async lifespan management."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.session import engine
from app.routers import (
    admin,
    auth,
    cards,
    coding,
    dashboard,
    gamification,
    health,
    interviews,
    journal,
    mentor,
    problems,
    recommendations,
    replays,
    reports,
    roadmap,
    revision,
    users,
    workspace,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle."""
    try:
        yield
    finally:
        await engine.dispose()


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    application = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router, prefix=settings.API_V1_PREFIX)
    application.include_router(auth.router, prefix=settings.API_V1_PREFIX)
    application.include_router(users.router, prefix=settings.API_V1_PREFIX)
    application.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
    application.include_router(problems.router, prefix=settings.API_V1_PREFIX)
    application.include_router(roadmap.router, prefix=settings.API_V1_PREFIX)
    application.include_router(recommendations.router, prefix=settings.API_V1_PREFIX)
    application.include_router(revision.router, prefix=settings.API_V1_PREFIX)
    application.include_router(workspace.router, prefix=settings.API_V1_PREFIX)
    application.include_router(replays.router, prefix=settings.API_V1_PREFIX)
    application.include_router(journal.router, prefix=settings.API_V1_PREFIX)
    application.include_router(cards.router, prefix=settings.API_V1_PREFIX)
    application.include_router(interviews.router, prefix=settings.API_V1_PREFIX)
    application.include_router(reports.router, prefix=settings.API_V1_PREFIX)
    application.include_router(gamification.router, prefix=settings.API_V1_PREFIX)
    application.include_router(mentor.router, prefix=settings.API_V1_PREFIX)
    application.include_router(admin.router, prefix=settings.API_V1_PREFIX)
    application.include_router(coding.router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
