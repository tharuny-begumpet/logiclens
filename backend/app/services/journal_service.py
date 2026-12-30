"""Logic Journal service for post-solve reflections with AI summaries."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.logic_journal import LogicJournal
from app.models.user import User
from app.repositories.journal_repository import JournalRepository
from app.schemas.reflections import (
    JournalAISummary,
    JournalCreateRequest,
    JournalEntryItem,
    JournalListResponse,
    JournalUpdateRequest,
)
from app.services import reflection_ai_service
from app.services.roadmap_service import canonical_pattern


def _entry_item(entry: LogicJournal, problem=None) -> JournalEntryItem:
    problem = problem if problem is not None else entry.problem
    ai_raw = entry.ai_summary_json if isinstance(entry.ai_summary_json, dict) else {}
    mistakes = entry.mistakes_noted if isinstance(entry.mistakes_noted, list) else []
    takeaways = entry.key_takeaways if isinstance(entry.key_takeaways, list) else []
    tags = entry.pattern_tags if isinstance(entry.pattern_tags, list) else []
    return JournalEntryItem(
        id=entry.id,
        problem_id=entry.problem_id,
        problem_title=problem.title if problem else None,
        pattern_category=str(tags[0]) if tags else (problem.pattern_category if problem else None),
        topic=problem.topic if problem else None,
        title=entry.title,
        what_clicked=entry.entry_text,
        mistakes_made=str(mistakes[0]) if mistakes else None,
        key_takeaway=str(takeaways[0]) if takeaways else None,
        ai_summary=JournalAISummary(
            key_insight=str(ai_raw.get("key_insight", "")),
            common_pitfall=str(ai_raw.get("common_pitfall", "")),
            review_tip=str(ai_raw.get("review_tip", "")),
            source=str(ai_raw.get("source", "fallback")),  # type: ignore[arg-type]
        ),
        confidence_rating=entry.confidence_rating,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


class JournalService:
    """Creates, lists, updates, and deletes reflection entries."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = JournalRepository(db)

    async def _get_problem_or_404(self, problem_id: int):
        problem = await self.repo.get_problem_by_id(problem_id)
        if problem is None or not problem.is_published:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Problem not found.",
            )
        return problem

    async def _summarize(
        self,
        *,
        what_clicked: str,
        mistakes_made: str | None,
        pattern: str,
    ) -> dict[str, str]:
        return await reflection_ai_service.summarize_journal_reflection(
            what_clicked=what_clicked,
            mistakes_made=mistakes_made,
            pattern=pattern,
        )

    async def create_entry(
        self,
        user: User,
        payload: JournalCreateRequest,
    ) -> JournalEntryItem:
        problem = await self._get_problem_or_404(payload.problem_id)
        pattern = canonical_pattern(str(problem.pattern_category)) or str(problem.pattern_category)

        summary = await self._summarize(
            what_clicked=payload.what_clicked,
            mistakes_made=payload.mistakes_made,
            pattern=pattern,
        )
        entry = LogicJournal(
            user_id=user.id,
            problem_id=problem.id,
            title=f"{problem.title} — Reflection",
            entry_text=payload.what_clicked.strip(),
            key_takeaways=[payload.key_takeaway.strip()] if payload.key_takeaway else [],
            mistakes_noted=[payload.mistakes_made.strip()] if payload.mistakes_made else [],
            pattern_tags=[pattern],
            confidence_rating=payload.confidence_rating,
            ai_summary_json=dict(summary),
        )
        await self.repo.add_journal(entry)
        await self.db.commit()
        await self.db.refresh(entry)
        return _entry_item(entry, problem)

    async def list_entries(
        self,
        user: User,
        *,
        topic: str | None = None,
        pattern: str | None = None,
        search: str | None = None,
    ) -> JournalListResponse:
        entries = await self.repo.get_journals(
            user.id,
            topic=topic,
            pattern=canonical_pattern(pattern) if pattern else None,
            search=search,
        )
        items = [_entry_item(entry) for entry in entries]
        return JournalListResponse(items=items, has_data=bool(items))

    async def update_entry(
        self,
        user: User,
        entry_id: int,
        payload: JournalUpdateRequest,
    ) -> JournalEntryItem:
        entry = await self.repo.get_journal(user.id, entry_id)
        if entry is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Journal entry not found.",
            )

        what_clicked = payload.what_clicked or entry.entry_text
        mistakes_made = payload.mistakes_made if payload.mistakes_made is not None else (
            str(entry.mistakes_noted[0]) if isinstance(entry.mistakes_noted, list) and entry.mistakes_noted else None
        )
        entry.entry_text = what_clicked.strip()
        if payload.mistakes_made is not None:
            entry.mistakes_noted = [payload.mistakes_made.strip()] if payload.mistakes_made.strip() else []
        if payload.key_takeaway is not None:
            entry.key_takeaways = [payload.key_takeaway.strip()] if payload.key_takeaway.strip() else []
        if payload.confidence_rating is not None:
            entry.confidence_rating = payload.confidence_rating

        pattern_tag = (
            str(entry.pattern_tags[0])
            if isinstance(entry.pattern_tags, list) and entry.pattern_tags
            else "Arrays"
        )
        summary = await self._summarize(
            what_clicked=entry.entry_text,
            mistakes_made=mistakes_made,
            pattern=pattern_tag,
        )
        entry.ai_summary_json = dict(summary)
        await self.db.commit()
        await self.db.refresh(entry)
        return _entry_item(entry)

    async def delete_entry(self, user: User, entry_id: int) -> None:
        entry = await self.repo.get_journal(user.id, entry_id)
        if entry is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Journal entry not found.",
            )
        await self.db.delete(entry)
        await self.db.commit()
