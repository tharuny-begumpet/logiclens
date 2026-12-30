"""Weekly AI Progress Report service aggregating 7-day activity and generating narrative."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta, timezone, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CORE_PATTERNS_LOOKUP
from app.models.user import User
from app.models.weekly_progress_report import WeeklyProgressReport
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.report import WeeklyReportListResponse, WeeklyReportResponse
from app.services import ai_json
from app.services.roadmap_service import pattern_mastery_map


def _clamp(v: float) -> float:
    return round(max(-100.0, min(100.0, float(v))), 1)


def _utc_window(week_start: date, week_end: date) -> tuple[datetime, datetime]:
    return (
        datetime(week_start.year, week_start.month, week_start.day, tzinfo=timezone.utc),
        datetime(week_end.year, week_end.month, week_end.day, 23, 59, 59, tzinfo=timezone.utc),
    )


def _build_report_response(report: WeeklyProgressReport) -> WeeklyReportResponse:
    return WeeklyReportResponse(
        id=report.id,
        week_start=report.week_start,
        week_end=report.week_end,
        problems_solved=report.problems_solved,
        replays_count=report.replays_count,
        journals_count=report.journals_count,
        logic_score_delta=report.logic_score_delta,
        confidence_delta=report.confidence_delta,
        most_improved_topic=report.most_improved_topic,
        focus_areas=list(report.focus_areas_json) if isinstance(report.focus_areas_json, list) else [],
        ai_summary=report.ai_summary,
        source=report.source,  # type: ignore[arg-type]
        created_at=report.created_at,
    )


class ReportService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ReportRepository(db)
        self.dash_repo = DashboardRepository(db)

    def _current_window(self) -> tuple[date, date]:
        today = date.today()
        return today - timedelta(days=6), today

    async def _aggregate(self, user: User, week_start: date, week_end: date) -> dict:
        window_start, window_end = _utc_window(week_start, week_end)

        problems_solved = await self.repo.count_solved_in_window(user.id, window_start, window_end)
        replays_count = await self.repo.count_replays_in_window(user.id, window_start, window_end)
        journals_count = await self.repo.count_journals_in_window(user.id, window_start, window_end)
        solved_topics = await self.repo.solved_topics_in_window(user.id, window_start, window_end)

        snapshots = await self.repo.progress_snapshots_in_window(user.id, week_start, week_end)
        logic_delta = 0.0
        confidence_delta = 0.0
        if len(snapshots) >= 2:
            logic_delta = _clamp(snapshots[-1].logic_score - snapshots[0].logic_score)
            confidence_delta = _clamp(snapshots[-1].confidence_score - snapshots[0].confidence_score)

        most_improved_topic: str | None = None
        if solved_topics:
            topic_counts = Counter(solved_topics)
            most_improved_topic = max(topic_counts, key=lambda k: (topic_counts[k], k))

        memory = await self.dash_repo.get_learning_memory(user.id)
        dna = await self.dash_repo.get_logic_dna(user.id)
        mastery = pattern_mastery_map(dna)
        weak_patterns: list[str] = []
        for item in (memory.weak_patterns if memory else None) or []:
            if isinstance(item, str):
                canonical = CORE_PATTERNS_LOOKUP.get(item.strip().lower())
                if canonical and canonical not in weak_patterns:
                    weak_patterns.append(canonical)
        low_mastery = sorted(
            ((pattern, score) for pattern, score in mastery.items() if 0 < score < 35.0),
            key=lambda x: x[1],
        )
        for pattern, _ in low_mastery:
            if pattern not in weak_patterns:
                weak_patterns.append(pattern)
        focus_areas = weak_patterns[:3]

        return {
            "problems_solved": problems_solved,
            "replays_count": replays_count,
            "journals_count": journals_count,
            "logic_score_delta": logic_delta,
            "confidence_delta": confidence_delta,
            "most_improved_topic": most_improved_topic,
            "focus_areas": focus_areas,
        }

    async def _build_narrative(
        self,
        user: User,
        aggregates: dict,
    ) -> tuple[str, str]:
        system_prompt = (
            "You are LogicLens, a learning analytics coach. Write a motivating but honest weekly "
            "progress summary. Respond ONLY with JSON key \"summary\" (2-3 concise sentences)."
        )
        user_prompt = (
            f"Week summary for {user.full_name.split()[0]}: "
            f"Problems solved: {aggregates['problems_solved']}. "
            f"Logic score change: {aggregates['logic_score_delta']:+.1f}. "
            f"Confidence change: {aggregates['confidence_delta']:+.1f}. "
            f"Most improved topic: {aggregates['most_improved_topic'] or 'none'}. "
            f"Focus areas: {', '.join(aggregates['focus_areas']) or 'keep building foundations'}. "
            f"Replays: {aggregates['replays_count']}, Journal entries: {aggregates['journals_count']}."
        )
        parsed = await ai_json.provider_call(system_prompt, user_prompt)
        if parsed and str(parsed.get("summary", "")).strip():
            return str(parsed["summary"]).strip(), ai_json.select_provider()

        # Deterministic fallback
        name = user.full_name.split()[0]
        ps = aggregates["problems_solved"]
        ld = aggregates["logic_score_delta"]
        cd = aggregates["confidence_delta"]
        topic = aggregates["most_improved_topic"]
        focus = aggregates["focus_areas"]

        if ps > 0 and ld >= 0:
            line1 = (
                f"Strong week, {name} — {ps} problem(s) solved with a "
                f"{ld:+.1f} logic-score shift and {cd:+.1f} confidence change."
            )
        elif ps > 0:
            line1 = (
                f"You solved {ps} problem(s) this week, {name}, though your logic score "
                f"dipped {ld:.1f} points — focus on the reasoning steps, not just the solution."
            )
        else:
            line1 = (
                f"No problems solved this week, {name}. Consistency compounds — "
                "even one problem per day builds lasting pattern fluency."
            )

        line2 = (
            f"{'Your biggest gain was in ' + topic + '.' if topic else 'No single topic stood out as most improved.'} "
            f"{'Keep reinforcing: ' + ', '.join(focus) + '.' if focus else 'Keep exploring new patterns.'}"
        )

        return f"{line1} {line2.strip()}", "fallback"

    async def generate(self, user: User) -> WeeklyReportResponse:
        week_start, week_end = self._current_window()
        aggregates = await self._aggregate(user, week_start, week_end)
        narrative, source = await self._build_narrative(user, aggregates)

        existing = await self.repo.get_report_for_week(user.id, week_start)
        if existing is not None:
            existing.week_end = week_end
            existing.problems_solved = aggregates["problems_solved"]
            existing.replays_count = aggregates["replays_count"]
            existing.journals_count = aggregates["journals_count"]
            existing.logic_score_delta = aggregates["logic_score_delta"]
            existing.confidence_delta = aggregates["confidence_delta"]
            existing.most_improved_topic = aggregates["most_improved_topic"]
            existing.focus_areas_json = aggregates["focus_areas"]
            existing.ai_summary = narrative
            existing.source = source
            await self.db.commit()
            await self.db.refresh(existing)
            return _build_report_response(existing)

        report = WeeklyProgressReport(
            user_id=user.id,
            week_start=week_start,
            week_end=week_end,
            problems_solved=aggregates["problems_solved"],
            replays_count=aggregates["replays_count"],
            journals_count=aggregates["journals_count"],
            logic_score_delta=aggregates["logic_score_delta"],
            confidence_delta=aggregates["confidence_delta"],
            most_improved_topic=aggregates["most_improved_topic"],
            focus_areas_json=aggregates["focus_areas"],
            ai_summary=narrative,
            source=source,
        )
        await self.repo.add_report(report)
        await self.db.commit()
        await self.db.refresh(report)
        return _build_report_response(report)

    async def latest(self, user: User) -> WeeklyReportResponse:
        week_start, _ = self._current_window()
        existing = await self.repo.get_report_for_week(user.id, week_start)
        if existing is not None:
            return _build_report_response(existing)
        return await self.generate(user)

    async def list_reports(self, user: User) -> WeeklyReportListResponse:
        reports = await self.repo.get_reports(user.id)
        return WeeklyReportListResponse(
            items=[_build_report_response(r) for r in reports],
            has_data=bool(reports),
        )
