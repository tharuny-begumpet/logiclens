"""Gamification service: leaderboard, achievement evaluation, title equipping."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import utc_now
from app.models.enums import EscapeRoomStatus
from app.models.user import User
from app.models.user_achievement import UserAchievement
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    AchievementItem,
    AchievementListResponse,
    EquipTitleRequest,
    EquipTitleResponse,
    LeaderboardEntry,
    LeaderboardResponse,
)
from app.services.roadmap_service import pattern_mastery_map


def _clamp(v: float) -> float:
    return round(max(0.0, min(100.0, float(v))), 1)


def _build_entry(rank: int, user: User, problems_solved: int, worlds_escaped: int) -> LeaderboardEntry:
    return LeaderboardEntry(
        rank=rank,
        user_id=user.id,
        display_name=user.full_name,
        active_title=getattr(user, "active_title", None),
        xp=int(user.xp or 0),
        current_streak=int(user.current_streak or 0),
        problems_solved=problems_solved,
        worlds_escaped=worlds_escaped,
    )


class GamificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = GamificationRepository(db)
        self.dash_repo = DashboardRepository(db)

    async def get_leaderboard(
        self,
        user: User,
        timeframe: str = "all_time",
        limit: int = 20,
    ) -> LeaderboardResponse:
        limit = min(max(1, limit), 100)
        if timeframe == "weekly":
            rows = await self.repo.leaderboard_weekly(limit)
        else:
            rows = await self.repo.leaderboard_all_time(limit)

        items = [_build_entry(rank + 1, u, ps, we) for rank, (u, ps, we) in enumerate(rows)]
        user_in_list = any(e.user_id == user.id for e in items)
        own_rank = None
        if not user_in_list:
            own_rank_int = await self.repo.all_time_rank_for_user(user.id)
            own_solved = await self.repo.get_solved_count(user.id)
            own_escaped = await self.repo.get_escaped_world_count(user.id)
            own_rank = _build_entry(own_rank_int, user, own_solved, own_escaped)

        return LeaderboardResponse(
            items=items,
            timeframe=timeframe,  # type: ignore[arg-type]
            total=len(items),
            own_rank=own_rank,
        )

    async def get_achievements(self, user: User) -> AchievementListResponse:
        achievements = await self.repo.get_all_achievements()
        earned_map = await self.repo.get_user_achievement_ids(user.id)
        memory = await self.dash_repo.get_learning_memory(user.id)
        dna = await self.dash_repo.get_logic_dna(user.id)
        mastery = pattern_mastery_map(dna)
        unlocked_count = 0
        newly: list[tuple] = []

        items: list[AchievementItem] = []
        for achievement in achievements:
            earned = earned_map.get(achievement.id)
            if earned is None:
                qualified = await self._evaluate_criterion(
                    user, achievement.criteria_json, memory=memory, dna=dna, mastery=mastery
                )
                if qualified:
                    new_row = UserAchievement(
                        user_id=user.id,
                        achievement_id=achievement.id,
                        unlocked_at=utc_now(),
                    )
                    await self.repo.add_user_achievement(new_row)
                    earned_map[achievement.id] = new_row
                    newly.append((achievement, new_row))

            is_unlocked = achievement.id in earned_map
            if is_unlocked:
                unlocked_count += 1
            hint = self._progress_hint(achievement.criteria_json, user, memory=memory)
            items.append(AchievementItem(
                id=achievement.id,
                slug=achievement.slug,
                name=achievement.name,
                description=achievement.description,
                category=achievement.category,
                icon=achievement.icon,
                xp_reward=achievement.xp_reward,
                coin_reward=achievement.coin_reward,
                title_reward=achievement.title_reward,
                unlocked=is_unlocked,
                unlocked_at=earned_map[achievement.id].unlocked_at if is_unlocked else None,
                progress_hint=hint,
            ))

        if newly:
            for achievement, _ in newly:
                user.xp = int(user.xp or 0) + int(achievement.xp_reward or 0)
                user.coins = int(user.coins or 0) + int(achievement.coin_reward or 0)
            await self.db.commit()

        return AchievementListResponse(items=items, unlocked_count=unlocked_count)

    async def _evaluate_criterion(
        self,
        user: User,
        criteria: dict[str, Any],
        *,
        memory=None,
        dna=None,
        mastery: dict | None = None,
    ) -> bool:
        ctype = str(criteria.get("type", ""))
        threshold = int(criteria.get("threshold", 1))
        if ctype == "problems_solved":
            count = await self.repo.get_solved_count(user.id)
            return count >= threshold
        if ctype == "streak_days":
            return int(user.current_streak or 0) >= threshold
        if ctype == "patterns_mastered":
            count = sum(1 for v in (mastery or {}).values() if float(v) >= 60.0)
            return count >= threshold
        if ctype == "journals_written":
            count = await self.repo.get_journal_count(user.id)
            return count >= threshold
        if ctype == "mock_interviews_completed":
            count = await self.repo.get_completed_interview_count(user.id)
            return count >= threshold
        if ctype == "interview_readiness_score":
            readiness = float(getattr(memory, "interview_readiness", 0.0) if memory else 0.0)
            return readiness >= float(threshold)
        if ctype == "worlds_escaped":
            count = await self.repo.get_escaped_world_count(user.id)
            return count >= threshold
        if ctype == "card_unlocks":
            count = await self.repo.get_card_unlock_count(user.id)
            return count >= threshold
        return False

    def _progress_hint(self, criteria: dict[str, Any], user: User, *, memory=None) -> str:
        ctype = str(criteria.get("type", ""))
        threshold = int(criteria.get("threshold", 1))
        if ctype == "problems_solved":
            return f"Solve {threshold} problem(s) to earn this."
        if ctype == "streak_days":
            current = int(user.current_streak or 0)
            return f"{current}/{threshold} days streak."
        if ctype == "streak_days":
            return f"Maintain a {threshold}-day streak."
        if ctype == "journals_written":
            return f"Write {threshold} journal entry(s)."
        if ctype == "mock_interviews_completed":
            return f"Complete {threshold} mock interview(s)."
        if ctype == "interview_readiness_score":
            readiness = float(getattr(memory, "interview_readiness", 0.0) if memory else 0.0)
            return f"{readiness:.1f}/{threshold} interview readiness score."
        if ctype == "worlds_escaped":
            return f"Escape {threshold} world(s)."
        if ctype == "card_unlocks":
            return f"Unlock {threshold} Logic Card(s)."
        if ctype == "patterns_mastered":
            return f"Master {threshold} pattern(s) to 60%+."
        return "Keep practicing to unlock this achievement."

    async def equip_title(self, user: User, payload: EquipTitleRequest) -> EquipTitleResponse:
        earned_map = await self.repo.get_user_achievement_ids(user.id)
        achievements = await self.repo.get_all_achievements()
        allowed_titles: set[str] = set()
        for achievement in achievements:
            if achievement.id in earned_map and achievement.title_reward:
                allowed_titles.add(achievement.title_reward)

        from sqlalchemy import select
        from app.models.escape_room_session import EscapeRoomSession
        stmt = select(EscapeRoomSession).where(
            EscapeRoomSession.user_id == user.id,
            EscapeRoomSession.status == EscapeRoomStatus.ESCAPED,
        )
        result = await self.db.execute(stmt)
        for session_row in result.scalars().all():
            rewards = session_row.rewards_json if isinstance(session_row.rewards_json, dict) else {}
            if reward_title := rewards.get("title"):
                allowed_titles.add(str(reward_title))

        if payload.title not in allowed_titles:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="You have not earned this title yet.",
            )
        user.active_title = payload.title
        await self.db.commit()
        return EquipTitleResponse(active_title=payload.title)
