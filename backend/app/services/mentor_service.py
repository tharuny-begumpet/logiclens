"""Mentor Panel service providing student roster and detail snapshots."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.mentor_repository import MentorRepository
from app.schemas.mentor import (
    DnaTrait,
    InterviewSummaryMini,
    JournalSummaryMini,
    ReplaySummaryMini,
    StudentDetailResponse,
    StudentListResponse,
    StudentSummary,
)
from app.core.security import ensure_utc


def _weak_patterns(memory) -> list[str]:
    if memory is None:
        return []
    return [str(item) for item in (memory.weak_patterns or []) if isinstance(item, str) and item.strip()]


def _dna_traits(dna) -> list[DnaTrait]:
    if dna is None:
        return []
    return [
        DnaTrait(key="pattern_recognition", label="Pattern Recognition", score=round(float(dna.pattern_recognition_score or 0), 1)),
        DnaTrait(key="decomposition", label="Decomposition", score=round(float(dna.decomposition_score or 0), 1)),
        DnaTrait(key="edge_cases", label="Edge Cases", score=round(float(dna.edge_case_score or 0), 1)),
        DnaTrait(key="complexity_intuition", label="Complexity Intuition", score=round(float(dna.complexity_intuition_score or 0), 1)),
        DnaTrait(key="debugging", label="Debugging", score=round(float(dna.debugging_score or 0), 1)),
        DnaTrait(key="consistency", label="Consistency", score=round(float(dna.consistency_score or 0), 1)),
    ]


def _summary(user, problems_solved: int, memory, **_) -> StudentSummary:
    return StudentSummary(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        xp=int(user.xp or 0),
        current_streak=int(user.current_streak or 0),
        problems_solved=problems_solved,
        weak_patterns=_weak_patterns(memory),
        interview_readiness=round(float(getattr(memory, "interview_readiness", 0.0) if memory else 0.0), 1),
        last_active_date=user.last_active_date,
    )


class MentorService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = MentorRepository(db)
        self.dash_repo = DashboardRepository(db)

    async def list_students(self, search: str | None) -> StudentListResponse:
        students = await self.repo.list_students(search)
        items: list[StudentSummary] = []
        for user in students:
            memory = await self.dash_repo.get_learning_memory(user.id)
            solved = await self.repo.get_solved_count(user.id)
            items.append(_summary(user, solved, memory))
        return StudentListResponse(items=items, has_data=bool(items))

    async def get_student_detail(self, student_id: int) -> StudentDetailResponse:
        user = await self.repo.get_student_by_id(student_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Student not found.")
        memory = await self.dash_repo.get_learning_memory(user.id)
        dna = await self.dash_repo.get_logic_dna(user.id)
        solved = await self.repo.get_solved_count(user.id)
        replays = await self.repo.get_recent_replays(user.id)
        journals = await self.repo.get_recent_journals(user.id)
        interviews = await self.repo.get_recent_interviews(user.id)

        replay_items = [
            ReplaySummaryMini(
                id=r.id,
                problem_title=r.problem.title if r.problem else "Deleted problem",
                pattern=r.selected_pattern,
                status=r.status.value,
                hints_used=int(r.hints_used or 0),
                created_at=ensure_utc(r.created_at),
            )
            for r in replays
        ]
        journal_items = [
            JournalSummaryMini(
                id=j.id,
                title=j.title,
                pattern_category=str(j.pattern_tags[0]) if isinstance(j.pattern_tags, list) and j.pattern_tags else None,
                confidence_rating=j.confidence_rating,
                created_at=ensure_utc(j.created_at),
            )
            for j in journals
        ]
        interview_items = [
            InterviewSummaryMini(
                id=iv.id,
                problem_title=iv.problem.title if iv.problem else "Deleted problem",
                persona=iv.persona.value,
                status=iv.status.value,
                overall_score=(
                    round(float(iv.scores_json.get("overall", 0)), 1)
                    if isinstance(iv.scores_json, dict)
                    else None
                ),
                started_at=ensure_utc(iv.started_at),
            )
            for iv in interviews
        ]
        return StudentDetailResponse(
            summary=_summary(user, solved, memory),
            logic_dna_traits=_dna_traits(dna),
            recent_replays=replay_items,
            recent_journals=journal_items,
            recent_interviews=interview_items,
        )
