"""Logic Replay service reconstructing staged reasoning journeys."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ReplayStatus
from app.models.logic_replay import LogicReplay
from app.models.user import User
from app.repositories.replay_repository import ReplayRepository
from app.schemas.reflections import (
    ReplayDetailResponse,
    ReplayInsight,
    ReplayListResponse,
    ReplaySummaryItem,
    ReplayTimelineStep,
)
from app.services import reflection_ai_service
from app.services.roadmap_service import canonical_pattern


def _timeline_steps(session_row: Any, problem_pattern: str) -> list[dict[str, str]]:
    steps: list[dict[str, str]] = []

    if session_row.pattern_choice or session_row.data_structure_choice:
        steps.append(
            {
                "title": f"Started with {session_row.pattern_choice or 'the pattern'}",
                "detail": (
                    f"Chose {session_row.pattern_choice or 'a pattern'} with "
                    f"{session_row.data_structure_choice or 'a fitting structure'} "
                    f"({session_row.approach_choice or 'general approach'})."
                ),
            }
        )
    if session_row.explanation_text:
        excerpt = " ".join(session_row.explanation_text.split())
        steps.append(
            {
                "title": "Reasoned before code",
                "detail": f"Explain-gate reflection: {excerpt[:220]}{'…' if len(excerpt) > 220 else ''}",
            }
        )
    canonical_choice = canonical_pattern(str(session_row.pattern_choice or "")) if session_row.pattern_choice else None
    canonical_problem = canonical_pattern(problem_pattern)
    if canonical_choice and canonical_problem and canonical_choice != canonical_problem:
        steps.append(
            {
                "title": f"Course-corrected to {canonical_problem}",
                "detail": (
                    f"Shifted from the chosen {canonical_choice} lens to the problem's canonical "
                    f"{canonical_problem} pattern."
                ),
            }
        )
    if session_row.algorithm_steps_json:
        step_count = len(session_row.algorithm_steps_json)
        steps.append(
            {
                "title": "Drafted the algorithm",
                "detail": (
                    f"Ordered {step_count} algorithm step(s) with pseudocode"
                    + (
                        f", declaring {session_row.time_complexity} time and "
                        f"{session_row.space_complexity} space."
                        if session_row.time_complexity
                        else "."
                    )
                ),
            }
        )
    if session_row.stage3_unlocked:
        steps.append(
            {
                "title": "Translated plan into code",
                "detail": f"Wrote and iterated on {session_row.language.value} implementation.",
            }
        )
    steps.append(
        {
            "title": (
                "Solved successfully"
                if session_row.status.value == "completed"
                else "Attempt in progress"
            ),
            "detail": (
                "Full test suite accepted after staged reasoning."
                if session_row.status.value == "completed"
                else "The journey continues; the workspace session remains open."
            ),
        }
    )
    return steps


def _summary_item(replay: LogicReplay) -> ReplaySummaryItem:
    problem = replay.problem
    return ReplaySummaryItem(
        id=replay.id,
        problem_id=replay.problem_id,
        problem_title=problem.title if problem else "Deleted problem",
        problem_pattern=problem.pattern_category if problem else (replay.selected_pattern or ""),
        problem_difficulty=problem.difficulty.value if problem else "",
        pattern=replay.selected_pattern,
        status=replay.status.value,
        hints_used=int(replay.hints_used or 0),
        duration_seconds=replay.duration_seconds,
        created_at=replay.created_at,
    )


class ReplayService:
    """Generates, lists, and details Logic Replays from workspace sessions."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ReplayRepository(db)

    async def generate_for_problem(
        self,
        user: User,
        problem_id: int,
        note: str | None = None,
    ) -> ReplayDetailResponse:
        problem = await self.repo.get_problem_by_id(problem_id)
        if problem is None or not problem.is_published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Problem not found.",
            )
        session_row = await self.repo.get_session_row(user.id, problem.id)
        if session_row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No workspace session exists for this problem yet.",
            )

        steps = _timeline_steps(session_row, str(problem.pattern_category))
        if note and note.strip():
            steps.insert(
                0,
                {"title": "Session note", "detail": note.strip()},
            )
        events: list[dict[str, Any]] = [
            {"order": index + 1, "title": step["title"], "detail": step["detail"]}
            for index, step in enumerate(steps)
        ]

        duration_seconds = int(
            max(
                0,
                (session_row.updated_at - session_row.created_at).total_seconds(),
            )
        )
        selected_pattern = (
            canonical_pattern(str(session_row.pattern_choice or ""))
            or canonical_pattern(str(problem.pattern_category))
            or str(problem.pattern_category)
        )
        stage_reached = (
            3
            if session_row.stage3_unlocked
            else (2 if session_row.stage2_unlocked else 1)
        )
        replay_status = (
            ReplayStatus.COMPLETED
            if session_row.status.value == "completed"
            else ReplayStatus.IN_PROGRESS
        )

        replay = await self.repo.get_replay_for_problem(user.id, problem.id)
        if replay is None:
            replay = LogicReplay(user_id=user.id, problem_id=problem.id)
            await self.repo.add_replay(replay)

        replay.language = session_row.language
        replay.stage_reached = stage_reached
        replay.selected_pattern = selected_pattern
        replay.events = events
        replay.hints_used = int(session_row.hints_used or 0)
        replay.duration_seconds = duration_seconds
        replay.status = replay_status
        await self.db.commit()

        return await self.get_replay_detail(user, replay.id)

    async def list_replays(
        self,
        user: User,
        *,
        problem_id: int | None = None,
        pattern: str | None = None,
    ) -> ReplayListResponse:
        canonical = canonical_pattern(pattern) if pattern else None
        replays = await self.repo.get_replays(
            user.id,
            problem_id=problem_id,
            pattern=canonical,
        )
        items = [_summary_item(replay) for replay in replays]
        return ReplayListResponse(items=items, has_data=bool(items))

    async def get_replay_detail(self, user: User, replay_id: int) -> ReplayDetailResponse:
        replay = await self.repo.get_replay(user.id, replay_id)
        if replay is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Logic Replay not found.",
            )

        raw_steps = replay.events if isinstance(replay.events, list) else []
        steps = [
            ReplayTimelineStep(
                order=index + 1,
                title=str(step.get("title", "")),
                detail=str(step.get("detail", "")),
            )
            for index, step in enumerate(raw_steps)
            if isinstance(step, dict)
        ]

        insight_raw = replay.insight_json if isinstance(replay.insight_json, dict) else None
        if insight_raw is None:
            titles = [step.title for step in steps]
            insight_raw = await reflection_ai_service.build_replay_insight(
                journey_titles=titles,
                pattern=replay.selected_pattern or "Arrays",
                hints_used=int(replay.hints_used or 0),
            )
            replay.insight_json = dict(insight_raw)
            await self.db.commit()

        return ReplayDetailResponse(
            summary=_summary_item(replay),
            steps=steps,
            insight=ReplayInsight(
                message=str(insight_raw.get("message", "")),
                focus_pattern=str(insight_raw.get("focus_pattern", replay.selected_pattern or "Arrays")),
                source=str(insight_raw.get("source", "fallback")),  # type: ignore[arg-type]
            ),
        )
