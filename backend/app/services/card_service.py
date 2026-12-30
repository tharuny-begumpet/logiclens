"""Collectible Logic Card service computing per-user unlock eligibility."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CORE_PATTERNS, CORE_PATTERNS_LOOKUP
from app.core.security import utc_now
from app.models.logic_card_definition import LogicCardDefinition
from app.models.user import User
from app.models.user_logic_card import UserLogicCard
from app.repositories.card_repository import CardRepository
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.reflections import (
    LogicCardDetailResponse,
    LogicCardListResponse,
    LogicCardSummary,
)
from app.services.roadmap_service import pattern_mastery_map

CARD_UNLOCK_SOLVED_THRESHOLD: int = 1
CARD_UNLOCK_MASTERY_PERCENT: float = 60.0


def _string_list(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


class CardService:
    """Lists catalog cards with unlock state and records new unlocks."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CardRepository(db)
        self.dashboard_repo = DashboardRepository(db)

    async def _eligibility_inputs(
        self,
        user: User,
    ) -> tuple[list[LogicCardDefinition], dict[int, UserLogicCard], dict[str, int], dict[str, float]]:
        definitions = await self.repo.get_all_definitions()
        unlocks = await self.repo.get_user_unlocks(user.id)
        solved_counts = await self.repo.solved_pattern_counts(user.id)
        dna = await self.dashboard_repo.get_logic_dna(user.id)
        mastery = pattern_mastery_map(dna)
        return definitions, unlocks, solved_counts, mastery

    @staticmethod
    def _pattern_key(definition: LogicCardDefinition) -> str:
        return CORE_PATTERNS_LOOKUP.get(str(definition.pattern_category).strip().lower(), str(definition.pattern_category))

    @staticmethod
    def _unlock_reason(
        *,
        solved_count: int,
        mastery_percent: float,
    ) -> str | None:
        if solved_count >= CARD_UNLOCK_SOLVED_THRESHOLD:
            return "solved_problem"
        if mastery_percent >= CARD_UNLOCK_MASTERY_PERCENT:
            return "pattern_mastery"
        return None

    async def evaluate_and_record_unlocks(
        self,
        user: User,
        *,
        commit: bool = True,
    ) -> list[str]:
        """Persist newly earned unlocks and return their pattern names."""
        definitions, unlocks, solved_counts, mastery = await self._eligibility_inputs(user)
        newly_unlocked: list[str] = []
        for definition in definitions:
            pattern = self._pattern_key(definition)
            reason = self._unlock_reason(
                solved_count=solved_counts.get(pattern, solved_counts.get(definition.pattern_category, 0)),
                mastery_percent=mastery.get(pattern, 0.0),
            )
            if reason is None or definition.id in unlocks:
                continue
            newly_unlocked.append(pattern)
            await self.repo.add_unlock(
                UserLogicCard(
                    user_id=user.id,
                    card_id=definition.id,
                    unlocked_at=utc_now(),
                    unlock_reason=f"{pattern}:{reason}",
                )
            )
        if newly_unlocked and commit:
            await self.db.commit()
        return newly_unlocked

    async def list_cards(self, user: User) -> LogicCardListResponse:
        await self.evaluate_and_record_unlocks(user)
        definitions, unlocks, solved_counts, mastery = await self._eligibility_inputs(user)
        items: list[LogicCardSummary] = []
        unlocked_count = 0
        pattern_order = {pattern: index for index, pattern in enumerate(CORE_PATTERNS)}
        ranked = sorted(
            definitions,
            key=lambda definition: pattern_order.get(self._pattern_key(definition), 99),
        )
        for definition in ranked:
            pattern = self._pattern_key(definition)
            solved_count = solved_counts.get(pattern, solved_counts.get(definition.pattern_category, 0))
            mastery_percent = mastery.get(pattern, 0.0)
            unlock_row = unlocks.get(definition.id)
            unlocked = unlock_row is not None
            reason: str | None = None
            if unlocked:
                unlocked_count += 1
                reason = (
                    "solved_problem"
                    if unlock_row.unlock_reason.endswith("solved_problem")
                    else "pattern_mastery"
                )
            items.append(
                LogicCardSummary(
                    id=definition.id,
                    pattern=pattern,
                    title=definition.title,
                    unlocked=unlocked,
                    solved_count=solved_count,
                    mastery_percent=mastery_percent,
                    unlock_reason=reason,  # type: ignore[arg-type]
                )
            )
        return LogicCardListResponse(items=items, unlocked_count=unlocked_count)

    async def get_card(self, user: User, card_id: int) -> LogicCardDetailResponse:
        definition = await self.repo.get_definition(card_id)
        if definition is None or not definition.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Logic Card not found.",
            )
        await self.evaluate_and_record_unlocks(user)
        definitions, unlocks, solved_counts, mastery = await self._eligibility_inputs(user)
        if not any(item.id == definition.id for item in definitions):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Logic Card not found.",
            )
        pattern = self._pattern_key(definition)
        solved_count = solved_counts.get(pattern, solved_counts.get(definition.pattern_category, 0))
        mastery_percent = mastery.get(pattern, 0.0)
        unlock_row = unlocks.get(definition.id)
        unlocked = unlock_row is not None
        reason: str | None = None
        if unlocked:
            reason = (
                "solved_problem"
                if unlock_row.unlock_reason.endswith("solved_problem")
                else "pattern_mastery"
            )
        return LogicCardDetailResponse(
            id=definition.id,
            pattern=pattern,
            title=definition.title,
            unlocked=unlocked,
            solved_count=solved_count,
            mastery_percent=mastery_percent,
            unlock_reason=reason,  # type: ignore[arg-type]
            when_to_use=definition.when_to_use if unlocked else None,
            time_complexity=definition.time_complexity if unlocked else None,
            space_complexity=definition.space_complexity if unlocked else None,
            common_mistakes=_string_list(definition.common_mistakes) if unlocked else [],
            interview_questions=_string_list(definition.interview_questions) if unlocked else [],
        )
