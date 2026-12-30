"""Dashboard analytics service computing summary, Logic DNA, mastery, and progress."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CORE_PATTERNS, CORE_PATTERNS_LOOKUP
from app.core.security import ensure_utc, utc_now
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.dashboard import (
    DailyChallengeCard,
    DashboardProgressResponse,
    DashboardSummaryResponse,
    LogicDnaResponse,
    LogicDnaTrait,
    PatternMasteryResponse,
    PatternStatus,
    PatternStrengthItem,
    ProgressDeltas,
    ProgressPoint,
    ProgressRange,
    RecentActivityItem,
)
from app.services.ai_insight_service import get_daily_ai_insight

_RANGE_DAYS: dict[ProgressRange, int] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
}


def _clamp_score(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


def _classify_pattern(mastery: float) -> PatternStatus:
    if mastery >= 70.0:
        return "strong"
    if mastery >= 35.0:
        return "developing"
    return "focus"


def _extract_topic_names(items: list[Any] | None) -> list[str]:
    if not items:
        return []
    names: list[str] = []
    for item in items:
        if isinstance(item, str) and item.strip():
            names.append(item.strip())
        elif isinstance(item, dict):
            name = str(item.get("pattern") or item.get("topic") or item.get("name") or "").strip()
            if name:
                names.append(name)
    # Deduplicate preserving order
    return list(dict.fromkeys(names))


def _normalize_pattern_mastery(dna: LogicDNA | None) -> tuple[list[PatternStrengthItem], bool]:
    raw_vector: dict[str, Any] = dna.skill_vector if (dna and isinstance(dna.skill_vector, dict)) else {}
    normalized_values: dict[str, float] = {}
    for key, raw_val in raw_vector.items():
        canonical = CORE_PATTERNS_LOOKUP.get(str(key).strip().lower())
        if canonical is None:
            continue
        score = 0.0
        if isinstance(raw_val, (int, float)):
            score = float(raw_val)
        elif isinstance(raw_val, dict):
            candidate = raw_val.get("mastery")
            if candidate is None:
                candidate = raw_val.get("score")
            if candidate is None:
                candidate = raw_val.get("percent")
            if isinstance(candidate, (int, float)):
                score = float(candidate)
        normalized_values[canonical] = _clamp_score(score)

    items: list[PatternStrengthItem] = []
    has_data = False
    for pattern in CORE_PATTERNS:
        mastery = normalized_values.get(pattern, 0.0)
        if mastery > 0.0:
            has_data = True
        items.append(
            PatternStrengthItem(
                pattern=pattern,
                mastery_percent=mastery,
                status=_classify_pattern(mastery),
            )
        )
    return items, has_data


def _compute_logic_score(dna: LogicDNA | None) -> float:
    if dna is None:
        return 0.0
    scores = [
        dna.pattern_recognition_score,
        dna.decomposition_score,
        dna.edge_case_score,
        dna.complexity_intuition_score,
        dna.debugging_score,
        dna.consistency_score,
    ]
    return _clamp_score(sum(scores) / len(scores))


def _compute_interview_readiness(
    *,
    logic_score: float,
    average_mastery: float,
    memory: LearningMemory | None,
    has_activity: bool,
) -> float:
    if not has_activity and logic_score == 0.0 and average_mastery == 0.0:
        return 0.0
    hint_dep = _clamp_score(memory.hint_dependency_score) if memory else 0.0
    low_hint_bonus = max(0.0, 100.0 - hint_dep)
    readiness = (logic_score * 0.5) + (average_mastery * 0.3) + (low_hint_bonus * 0.2)
    return _clamp_score(readiness)


def _derive_archetype(dna: LogicDNA | None, logic_score: float) -> str:
    if dna and dna.dominant_archetype:
        return dna.dominant_archetype
    if logic_score == 0.0:
        return "Emerging Strategist"
    trait_map = {
        "Pattern Architect": dna.pattern_recognition_score if dna else 0.0,
        "Systems Decomposer": dna.decomposition_score if dna else 0.0,
        "Edge-Case Hunter": dna.edge_case_score if dna else 0.0,
        "Complexity Optimizer": dna.complexity_intuition_score if dna else 0.0,
        "Root-Cause Debugger": dna.debugging_score if dna else 0.0,
        "Consistent Builder": dna.consistency_score if dna else 0.0,
    }
    return max(trait_map.items(), key=lambda pair: pair[1])[0]


def _build_dna_coaching(
    *,
    pattern_profile: list[PatternStrengthItem],
    has_data: bool,
) -> tuple[str, str]:
    if not has_data:
        return (
            "Your Logic DNA profile is ready to grow. As you practice identifying patterns and "
            "explaining your thinking before coding, this chart will map your strengths.",
            "Arrays",
        )

    ranked = sorted(pattern_profile, key=lambda item: item.mastery_percent, reverse=True)
    strongest = [item.pattern for item in ranked if item.mastery_percent >= 65.0][:2]
    # Next milestone: highest-impact developing or focus pattern not yet mastered.
    developing = [item for item in ranked if item.mastery_percent < 65.0]
    next_milestone = (
        sorted(developing, key=lambda item: (item.mastery_percent == 0.0, item.mastery_percent))[0].pattern
        if developing
        else ranked[-1].pattern
    )

    if len(strongest) >= 2:
        message = (
            f"Your Logic DNA shows excellent understanding of {strongest[0]} and {strongest[1]}. "
            f"Your next milestone is {next_milestone}."
        )
    elif len(strongest) == 1:
        message = (
            f"Your Logic DNA shows strong command of {strongest[0]}. "
            f"Your next milestone is building fluency in {next_milestone}."
        )
    else:
        leader = ranked[0].pattern
        message = (
            f"You are gaining momentum in {leader}. Keep practicing structured reasoning — "
            f"your next milestone is {next_milestone}."
        )
    return message, next_milestone


class DashboardService:
    """Read-only analytics service aggregating user dashboard data."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = DashboardRepository(db)

    async def get_summary(self, user: User) -> DashboardSummaryResponse:
        memory = await self.repo.get_learning_memory(user.id)
        dna = await self.repo.get_logic_dna(user.id)
        patterns, has_pattern_data = _normalize_pattern_mastery(dna)

        replays = await self.repo.get_recent_replays(user.id, limit=6)
        journals = await self.repo.get_recent_journals(user.id, limit=6)

        activity_items: list[RecentActivityItem] = []
        for replay in replays:
            problem_title = replay.problem.title if replay.problem else "Algorithm Session"
            pattern_cat = (
                replay.selected_pattern
                or (replay.problem.pattern_category if replay.problem else None)
            )
            activity_items.append(
                RecentActivityItem(
                    id=f"replay-{replay.id}",
                    activity_type="replay",
                    title=problem_title,
                    subtitle=f"Stage {replay.stage_reached} · {replay.language.value.upper()}",
                    pattern_category=pattern_cat,
                    status=replay.status.value,
                    timestamp=ensure_utc(replay.updated_at),
                )
            )

        for journal in journals:
            subtitle = (
                journal.problem.title if journal.problem else "Logic reflection entry"
            )
            tag = (
                str(journal.pattern_tags[0])
                if isinstance(journal.pattern_tags, list) and journal.pattern_tags
                else None
            )
            activity_items.append(
                RecentActivityItem(
                    id=f"journal-{journal.id}",
                    activity_type="journal",
                    title=journal.title,
                    subtitle=subtitle,
                    pattern_category=tag,
                    status=None,
                    timestamp=ensure_utc(journal.updated_at),
                )
            )

        activity_items.sort(key=lambda item: item.timestamp, reverse=True)
        recent_activity = activity_items[:8]

        strong_topics = _extract_topic_names(memory.strong_patterns if memory else None)
        weak_topics = _extract_topic_names(memory.weak_patterns if memory else None)

        if not strong_topics and has_pattern_data:
            strong_topics = [
                item.pattern
                for item in sorted(patterns, key=lambda p: p.mastery_percent, reverse=True)
                if item.status == "strong"
            ][:4]
        if not weak_topics and has_pattern_data:
            weak_topics = [
                item.pattern
                for item in sorted(patterns, key=lambda p: p.mastery_percent)
                if item.status == "focus"
            ][:4]

        logic_score = _compute_logic_score(dna)
        avg_mastery = (
            round(sum(item.mastery_percent for item in patterns) / len(patterns), 1)
            if patterns
            else 0.0
        )
        has_activity = bool(recent_activity or user.xp > 0 or has_pattern_data or logic_score > 0)
        readiness = _compute_interview_readiness(
            logic_score=logic_score,
            average_mastery=avg_mastery,
            memory=memory,
            has_activity=has_activity,
        )

        daily_challenge: DailyChallengeCard | None = None
        published_count = await self.repo.get_published_problems_count()
        if published_count > 0:
            offset = utc_now().date().toordinal() % published_count
            problem = await self.repo.get_published_problem_at_offset(offset)
            if problem is not None:
                daily_challenge = DailyChallengeCard(
                    id=problem.id,
                    slug=problem.slug,
                    title=problem.title,
                    difficulty=problem.difficulty.value,
                    pattern_category=problem.pattern_category,
                )

        insight = await get_daily_ai_insight(
            user_id=user.id,
            full_name=user.full_name,
            persona=user.ai_persona_default,
            strong_topics=strong_topics,
            weak_topics=weak_topics,
            current_streak=user.current_streak,
            logic_score=logic_score,
        )

        return DashboardSummaryResponse(
            logic_score=logic_score,
            xp=user.xp,
            coins=user.coins,
            current_streak=user.current_streak,
            longest_streak=user.longest_streak,
            interview_readiness=readiness,
            daily_challenge=daily_challenge,
            strong_topics=strong_topics,
            weak_topics=weak_topics,
            recent_activity=recent_activity,
            daily_ai_insight=insight,
            is_new_user=not has_activity,
        )

    async def get_logic_dna(self, user: User) -> LogicDnaResponse:
        dna = await self.repo.get_logic_dna(user.id)
        pattern_profile, has_pattern_data = _normalize_pattern_mastery(dna)
        pattern_profile_sorted = sorted(
            pattern_profile,
            key=lambda item: item.mastery_percent,
            reverse=True,
        )
        logic_score = _compute_logic_score(dna)
        has_data = has_pattern_data or logic_score > 0.0

        traits = [
            LogicDnaTrait(
                key="pattern_recognition",
                label="Pattern Recognition",
                score=_clamp_score(dna.pattern_recognition_score if dna else 0.0),
            ),
            LogicDnaTrait(
                key="decomposition",
                label="Decomposition",
                score=_clamp_score(dna.decomposition_score if dna else 0.0),
            ),
            LogicDnaTrait(
                key="edge_cases",
                label="Edge-Case Awareness",
                score=_clamp_score(dna.edge_case_score if dna else 0.0),
            ),
            LogicDnaTrait(
                key="complexity_intuition",
                label="Complexity Intuition",
                score=_clamp_score(dna.complexity_intuition_score if dna else 0.0),
            ),
            LogicDnaTrait(
                key="debugging",
                label="Debugging Clarity",
                score=_clamp_score(dna.debugging_score if dna else 0.0),
            ),
            LogicDnaTrait(
                key="consistency",
                label="Consistency",
                score=_clamp_score(dna.consistency_score if dna else 0.0),
            ),
        ]

        coaching_message, next_milestone = _build_dna_coaching(
            pattern_profile=pattern_profile_sorted,
            has_data=has_data,
        )
        return LogicDnaResponse(
            dominant_archetype=_derive_archetype(dna, logic_score),
            coaching_message=coaching_message,
            next_milestone=next_milestone,
            traits=traits,
            pattern_profile=pattern_profile_sorted,
            has_data=has_data,
        )

    async def get_pattern_mastery(self, user: User) -> PatternMasteryResponse:
        dna = await self.repo.get_logic_dna(user.id)
        patterns, has_data = _normalize_pattern_mastery(dna)
        average_mastery = round(sum(p.mastery_percent for p in patterns) / len(patterns), 1)
        strongest = max(patterns, key=lambda p: p.mastery_percent).pattern if has_data else None
        focus = min(patterns, key=lambda p: p.mastery_percent).pattern if has_data else "Arrays"
        return PatternMasteryResponse(
            patterns=patterns,
            average_mastery=average_mastery,
            strongest_pattern=strongest,
            focus_pattern=focus,
            total_patterns=len(CORE_PATTERNS),
            has_data=has_data,
        )

    async def get_progress(
        self,
        user: User,
        *,
        range_key: ProgressRange,
        today: date | None = None,
    ) -> DashboardProgressResponse:
        end_date = today or utc_now().date()
        days = _RANGE_DAYS[range_key]
        start_date = end_date - timedelta(days=days - 1)

        rows = await self.repo.get_progress_series(user.id, start_date, end_date)
        series = [
            ProgressPoint(
                date=row.progress_date,
                logic_score=_clamp_score(row.logic_score),
                confidence_score=_clamp_score(row.confidence_score),
                thinking_speed_score=_clamp_score(row.thinking_speed_score),
                hint_dependency_score=_clamp_score(row.hint_dependency_score),
                interview_readiness=_clamp_score(row.interview_readiness),
                xp_earned=row.xp_earned,
                coins_earned=row.coins_earned,
                problems_attempted=row.problems_attempted,
                problems_completed=row.problems_completed,
            )
            for row in rows
        ]

        if len(series) >= 2:
            first, last = series[0], series[-1]
            deltas = ProgressDeltas(
                logic_score=round(last.logic_score - first.logic_score, 1),
                confidence_score=round(last.confidence_score - first.confidence_score, 1),
                thinking_speed_score=round(
                    last.thinking_speed_score - first.thinking_speed_score, 1
                ),
                hint_dependency_score=round(
                    last.hint_dependency_score - first.hint_dependency_score, 1
                ),
                interview_readiness=round(
                    last.interview_readiness - first.interview_readiness, 1
                ),
            )
        else:
            deltas = ProgressDeltas()

        return DashboardProgressResponse(
            range=range_key,
            start_date=start_date,
            end_date=end_date,
            has_data=bool(series),
            series=series,
            deltas=deltas,
        )
