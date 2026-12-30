"""Revision Mode service flagging weak problems with combined reason badges."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    REVISION_HINT_USAGE_THRESHOLD,
    REVISION_QUEUE_LIMIT,
    REVISION_SLOW_DURATION_SECONDS,
    REVISION_WEAK_MASTERY_PERCENT,
)
from app.core.security import ensure_utc
from app.models.enums import ProblemStatus, ReplayStatus
from app.models.learning_memory import LearningMemory
from app.models.problem import Problem
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.problem_repository import ProblemRepository
from app.schemas.problems import RevisionItem, RevisionQueueResponse
from app.services.roadmap_service import canonical_pattern, pattern_mastery_map

_REASON_WEIGHTS: dict[str, int] = {
    "high_hint_usage": 3,
    "incorrect_attempts": 3,
    "slow_thinking": 2,
    "weak_topic": 2,
}

_REASON_ORDER: tuple[str, ...] = (
    "high_hint_usage",
    "incorrect_attempts",
    "slow_thinking",
    "weak_topic",
)


def _weak_pattern_names(memory: LearningMemory | None) -> list[str]:
    names: list[str] = []
    for item in (memory.weak_patterns if memory else None) or []:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict):
            name = str(item.get("pattern") or item.get("topic") or item.get("name") or "").strip()
            if name:
                names.append(name)
    return list(dict.fromkeys(names))


class RevisionService:
    """Builds the Revision Mode queue from replay, journal, memory, and DNA signals."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProblemRepository(db)
        self.dashboard_repo = DashboardRepository(db)

    async def get_revision_queue(self, user: User) -> RevisionQueueResponse:
        memory = await self.dashboard_repo.get_learning_memory(user.id)
        dna = await self.dashboard_repo.get_logic_dna(user.id)
        mastery = pattern_mastery_map(dna)

        weak_names = _weak_pattern_names(memory)
        weak_set = {name.lower() for name in weak_names}
        # Positive-but-low mastery patterns also count as weak topics.
        for pattern, score in mastery.items():
            if 0.0 < score < REVISION_WEAK_MASTERY_PERCENT:
                weak_set.add(pattern.lower())

        status_rows = await self.repo.get_user_status_rows(user.id)
        status_by_problem = {row.problem_id: row.status for row in status_rows}

        flagged: dict[int, dict[str, Any]] = {}

        def _flag(problem: Problem | None, reason: str, activity_at: datetime | None = None) -> None:
            if problem is None:
                return
            entry = flagged.setdefault(
                problem.id,
                {"problem": problem, "reasons": set(), "latest": None},
            )
            entry["reasons"].add(reason)
            if activity_at is not None:
                current_latest = entry["latest"]
                if current_latest is None or activity_at > current_latest:
                    entry["latest"] = activity_at

        replays = await self.repo.get_user_replays(user.id)
        for replay in replays:
            problem = replay.problem
            reasons: list[str] = []
            if int(replay.hints_used or 0) >= REVISION_HINT_USAGE_THRESHOLD:
                reasons.append("high_hint_usage")
            if replay.status == ReplayStatus.ABANDONED:
                reasons.append("incorrect_attempts")
            if replay.duration_seconds is not None and (
                int(replay.duration_seconds) >= REVISION_SLOW_DURATION_SECONDS
            ):
                reasons.append("slow_thinking")
            activity_at = ensure_utc(replay.updated_at)
            for reason in reasons:
                _flag(problem, reason, activity_at)

        journals = await self.repo.get_user_journals(user.id)
        for journal in journals:
            has_mistakes = bool(
                isinstance(journal.mistakes_noted, list) and journal.mistakes_noted
            )
            low_confidence = journal.confidence_rating is not None and journal.confidence_rating <= 2
            if has_mistakes or low_confidence:
                _flag(journal.problem, "weak_topic", ensure_utc(journal.updated_at))

        published_problems = await self.repo.get_published_problems()
        for problem in published_problems:
            pattern_canonical = canonical_pattern(str(problem.pattern_category))
            topic_is_weak = problem.topic.strip().lower() in weak_set
            pattern_is_weak = pattern_canonical is not None and pattern_canonical.lower() in weak_set
            if topic_is_weak or pattern_is_weak:
                _flag(problem, "weak_topic", ensure_utc(problem.updated_at))

        ranked = sorted(
            flagged.values(),
            key=lambda entry: (
                -sum(_REASON_WEIGHTS[reason] for reason in entry["reasons"]),
                -(entry["latest"].timestamp() if entry["latest"] else 0.0),
            ),
        )[:REVISION_QUEUE_LIMIT]

        items = [
            RevisionItem(
                id=entry["problem"].id,
                slug=entry["problem"].slug,
                title=entry["problem"].title,
                difficulty=entry["problem"].difficulty.value,
                pattern_category=entry["problem"].pattern_category,
                topic=entry["problem"].topic,
                status=(
                    status_by_problem.get(entry["problem"].id, ProblemStatus.UNSOLVED).value
                    if entry["problem"].id in status_by_problem
                    else ProblemStatus.UNSOLVED.value
                ),
                reasons=[reason for reason in _REASON_ORDER if reason in entry["reasons"]],
            )
            for entry in ranked
        ]

        return RevisionQueueResponse(items=items, has_data=bool(items))
