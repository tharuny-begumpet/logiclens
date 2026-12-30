"""Logic Escape Room service: world progression, 5-room gates, and reward distribution."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    CORE_PATTERNS_LOOKUP,
    ESCAPE_ROOM_COINS_BASE,
    ESCAPE_ROOM_INITIAL_HINT_TOKENS,
    ESCAPE_ROOM_TIME_LIMIT_SECONDS,
    ESCAPE_ROOM_WORLD_BADGES,
    ESCAPE_ROOM_WORLD_TITLES,
    ESCAPE_ROOM_XP_BASE,
    ESCAPE_ROOM_XP_HINT_BONUS,
)
from app.core.security import ensure_utc, utc_now
from app.models.enums import EscapeRoomStatus, ProgrammingLanguage
from app.models.escape_room_session import EscapeRoomSession
from app.models.user import User
from app.models.world_unlock import WorldUnlock
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.escape_room_repository import EscapeRoomRepository
from app.schemas.escape_room import (
    EscapeVictoryResponse,
    GuideRequest,
    GuideResponse,
    HintRequest,
    HintResponse,
    Room1Request,
    Room2Request,
    Room3Request,
    Room4Request,
    Room5SubmitRequest,
    RoomResultResponse,
    RoomStatus,
    SessionProgressResponse,
    WorldListResponse,
    WorldSummary,
)
from app.services import escape_room_ai
from app.services import execution_service
from app.services.persona_service import review_code
from app.models.enums import WorkspacePersona
from app.schemas.workspace import ExecutionResultResponse


def _clamp(v: float) -> float:
    return round(max(0.0, min(100.0, float(v))), 1)


def _session_progress(session: EscapeRoomSession) -> SessionProgressResponse:
    world = session.world
    state: dict[str, Any] = dict(session.rooms_state_json) if isinstance(session.rooms_state_json, dict) else {}
    rooms: list[RoomStatus] = []
    for room_num in range(1, 6):
        room_key = str(room_num)
        room_data = state.get(room_key, {})
        passed = bool(room_data.get("passed", False))
        unlocked = room_num == 1 or bool(state.get(str(room_num - 1), {}).get("passed", False))
        rooms.append(
            RoomStatus(
                room=room_num,
                passed=passed,
                unlocked=unlocked,
                answer_snapshot=room_data.get("snapshot"),
            )
        )
    rewards = dict(session.rewards_json) if isinstance(session.rewards_json, dict) and session.rewards_json else None
    return SessionProgressResponse(
        session_id=session.id,
        world_id=session.world_id,
        world_title=world.title if world else "World",
        world_icon=world.icon if world else None,
        world_color=world.color_theme if world else None,
        current_room=session.current_room if session.current_room else 1,
        status=session.status.value,  # type: ignore[arg-type]
        hints_remaining=int(session.hints_remaining or 0),
        rooms=rooms,
        started_at=ensure_utc(session.started_at),
        rewards=rewards,
    )


class EscapeRoomService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = EscapeRoomRepository(db)
        self.dash_repo = DashboardRepository(db)

    async def _ensure_lab_unlock(self, user: User) -> None:
        worlds = await self.repo.list_worlds()
        lab = next((w for w in worlds if w.order_index == 0), None)
        if lab is None:
            return
        existing = await self.repo.get_unlock(user.id, lab.id)
        if existing is None:
            await self.repo.add_unlock(WorldUnlock(
                user_id=user.id,
                world_id=lab.id,
                unlocked_at=utc_now(),
            ))
            await self.db.commit()

    async def list_worlds(self, user: User) -> WorldListResponse:
        await self._ensure_lab_unlock(user)
        worlds = await self.repo.list_worlds()
        unlocked_ids = await self.repo.get_user_unlock_ids(user.id)

        items: list[WorldSummary] = []
        for world in worlds:
            unlocked = world.id in unlocked_ids
            escaped = False
            best_time = None
            if unlocked:
                best_time = await self.repo.get_best_time(user.id, world.id)
                escaped = best_time is not None
            items.append(WorldSummary(
                id=world.id,
                slug=world.slug,
                title=world.title,
                description=world.description,
                difficulty_tier=world.difficulty_tier,
                theme=world.theme,
                icon=world.icon,
                color_theme=world.color_theme,
                order_index=world.order_index,
                unlocked=unlocked,
                escaped=escaped,
                best_time_seconds=best_time,
            ))
        return WorldListResponse(items=items)

    async def start_or_resume(self, user: User, world_id: int) -> SessionProgressResponse:
        world = await self.repo.get_world(world_id)
        if world is None:
            raise HTTPException(status_code=404, detail="World not found.")
        unlocked_ids = await self.repo.get_user_unlock_ids(user.id)
        if world.id not in unlocked_ids:
            raise HTTPException(status_code=403, detail="This world is not yet unlocked.")

        existing = await self.repo.get_active_session(user.id, world.id)
        if existing is not None:
            return _session_progress(existing)

        problem = None
        config = world.rooms_config_json if isinstance(world.rooms_config_json, dict) else {}
        boss_config = config.get("room5", {})
        if boss_slug := boss_config.get("problem_slug"):
            problem = await self.repo.get_problem_by_slug(str(boss_slug))
        if problem is None:
            problem = await self.repo.get_first_published_problem()

        session = EscapeRoomSession(
            user_id=user.id,
            world_id=world.id,
            problem_id=problem.id if problem else None,
            status=EscapeRoomStatus.ACTIVE,
            current_stage=1,
            current_room=1,
            time_limit_seconds=ESCAPE_ROOM_TIME_LIMIT_SECONDS,
            time_remaining_seconds=ESCAPE_ROOM_TIME_LIMIT_SECONDS,
            hints_used=0,
            hints_remaining=ESCAPE_ROOM_INITIAL_HINT_TOKENS,
            rooms_state_json={},
            hints_used_json=[],
            rewards_json={},
            clues_unlocked=[],
            started_at=utc_now(),
        )
        await self.repo.add_session(session)
        await self.db.commit()
        session = await self.repo.get_active_session(user.id, world.id)
        return _session_progress(session)

    async def get_progress(self, user: User, session_id: int) -> SessionProgressResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        return _session_progress(session)

    def _get_session_active(self, user: User, session_id: int):
        return self.repo.get_session(user.id, session_id)

    async def _guard(self, user: User, session_id: int, required_room: int) -> EscapeRoomSession:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.status != EscapeRoomStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Session is no longer active.")
        state: dict = dict(session.rooms_state_json) if isinstance(session.rooms_state_json, dict) else {}
        if required_room > 1:
            prev_passed = state.get(str(required_room - 1), {}).get("passed", False)
            if not prev_passed:
                raise HTTPException(
                    status_code=400,
                    detail=f"Room {required_room - 1} must be passed before attempting Room {required_room}.",
                )
        return session

    def _canonical_pattern(self, name: str) -> str | None:
        return CORE_PATTERNS_LOOKUP.get(str(name).strip().lower())

    async def submit_room1(self, user: User, session_id: int, payload: Room1Request) -> RoomResultResponse:
        session = await self._guard(user, session_id, 1)
        config = dict(session.world.rooms_config_json or {})
        r1 = config.get("room1", {})

        expected_pattern = self._canonical_pattern(str(r1.get("expected_pattern", "")))
        expected_ds = str(r1.get("expected_data_structure", "")).strip().lower()
        chosen_pattern = self._canonical_pattern(payload.pattern)
        chosen_ds = payload.data_structure.strip().lower()

        passed = (
            chosen_pattern is not None
            and expected_pattern is not None
            and chosen_pattern == expected_pattern
            and chosen_ds == expected_ds
        )
        state = dict(session.rooms_state_json or {})
        state["1"] = {
            "passed": passed,
            "snapshot": {"pattern": payload.pattern, "data_structure": payload.data_structure},
        }
        session.rooms_state_json = state
        if passed:
            session.current_room = max(int(session.current_room or 1), 2)
            session.current_stage = max(int(session.current_stage or 1), 2)
        await self.db.commit()

        context = f"Pattern={payload.pattern}, Data Structure={payload.data_structure}"
        feedback_map, source = await escape_room_ai.socratic_guide(
            1,
            "submit" if not passed else "correct",
            context,
        )
        if passed:
            feedback_map = "Correct — the pattern and structure unlock the next chamber."
            source = "fallback"
        else:
            feedback_map = feedback_map or "Think about which category best handles repeated-element logic."
        return RoomResultResponse(passed=passed, feedback=feedback_map, next_room_unlocked=passed, source=source)  # type: ignore[arg-type]

    async def submit_room2(self, user: User, session_id: int, payload: Room2Request) -> RoomResultResponse:
        session = await self._guard(user, session_id, 2)
        config = dict(session.world.rooms_config_json or {})
        r2 = config.get("room2", {})
        correct_steps: list[str] = [str(s).strip() for s in r2.get("correct_steps", [])]
        submitted: list[str] = [str(s).strip() for s in payload.steps]
        passed = submitted == correct_steps
        state = dict(session.rooms_state_json or {})
        state["2"] = {"passed": passed, "snapshot": {"steps": submitted}}
        session.rooms_state_json = state
        if passed:
            session.current_room = max(int(session.current_room or 2), 3)
        await self.db.commit()
        fb = "Algorithm steps are in the correct order — Room 3 unlocked." if passed else "The order is not quite right; trace what each step produces for the next to consume."
        return RoomResultResponse(passed=passed, feedback=fb, next_room_unlocked=passed, source="fallback")

    async def submit_room3(self, user: User, session_id: int, payload: Room3Request) -> RoomResultResponse:
        session = await self._guard(user, session_id, 3)
        config = dict(session.world.rooms_config_json or {})
        r3 = config.get("room3", {})
        correct_idx = int(r3.get("correct_option_index", -1))
        passed = payload.selected_option_index == correct_idx
        state = dict(session.rooms_state_json or {})
        state["3"] = {"passed": passed, "snapshot": {"selected": payload.selected_option_index}}
        session.rooms_state_json = state
        if passed:
            session.current_room = max(int(session.current_room or 3), 4)
        await self.db.commit()
        options: list = r3.get("options", [])
        chosen_text = options[payload.selected_option_index] if 0 <= payload.selected_option_index < len(options) else "unknown"
        fb = f"Correct — '{chosen_text}' is the logical bug. Room 4 unlocked." if passed else f"'{chosen_text}' is not the culprit; trace the smallest failing input through each expression."
        return RoomResultResponse(passed=passed, feedback=fb, next_room_unlocked=passed, source="fallback")

    async def submit_room4(self, user: User, session_id: int, payload: Room4Request) -> RoomResultResponse:
        session = await self._guard(user, session_id, 4)
        config = dict(session.world.rooms_config_json or {})
        r4 = config.get("room4", {})
        expected_tc = str(r4.get("expected_time_complexity", "O(n)")).strip()
        tc_match = payload.time_complexity.strip() == expected_tc

        all_fields_ok = all(
            len(field.strip()) >= 5
            for field in (
                payload.input_desc,
                payload.processing_desc,
                payload.output_desc,
                payload.algorithm_desc,
            )
        )
        passed = tc_match and all_fields_ok
        state = dict(session.rooms_state_json or {})
        state["4"] = {
            "passed": passed,
            "snapshot": {
                "time_complexity": payload.time_complexity,
                "input_desc": payload.input_desc[:80],
            },
        }
        session.rooms_state_json = state
        if passed:
            session.current_room = max(int(session.current_room or 4), 5)
        await self.db.commit()
        if not all_fields_ok:
            fb = "Each field must be filled with at least a brief description."
        elif not tc_match:
            fb = f"The expected complexity is {expected_tc}; reconsider how many times the core loop runs."
        else:
            fb = "Full solution blueprint accepted — the AI Boss Chamber is now open."
        return RoomResultResponse(passed=passed, feedback=fb, next_room_unlocked=passed, source="fallback")

    async def submit_room5(self, user: User, session_id: int, payload: Room5SubmitRequest) -> RoomResultResponse | EscapeVictoryResponse:
        session = await self._guard(user, session_id, 5)
        config = dict(session.world.rooms_config_json or {})
        r5 = config.get("room5", {})
        test_cases = r5.get("test_cases", [])

        language = ProgrammingLanguage(payload.language) if payload.language else ProgrammingLanguage.PYTHON
        execution: ExecutionResultResponse = await execution_service.run_execution(
            language=language,
            code=payload.code,
            raw_tests=test_cases,
            full_suite=True,
        )
        passed = execution.status == "accepted" and execution.total > 0

        if not passed:
            return RoomResultResponse(
                passed=False,
                feedback=f"Test suite: {execution.passed}/{execution.total} passed. Trace the failing cases before resubmitting.",
                next_room_unlocked=False,
                source="fallback",
            )

        state = dict(session.rooms_state_json or {})
        state["5"] = {"passed": True, "snapshot": {"status": execution.status}}
        session.rooms_state_json = state
        session.status = EscapeRoomStatus.ESCAPED
        session.current_room = 5
        session.completed_at = utc_now()

        hints_remaining = int(session.hints_remaining or 0)
        world = session.world
        order_index = int(world.order_index or 0)
        xp_earned = ESCAPE_ROOM_XP_BASE * (1 + order_index) + ESCAPE_ROOM_XP_HINT_BONUS * hints_remaining
        coins_earned = ESCAPE_ROOM_COINS_BASE * (1 + order_index)
        badge = ESCAPE_ROOM_WORLD_BADGES.get(world.slug, "Escapee")
        title = ESCAPE_ROOM_WORLD_TITLES.get(world.slug, "Escapee")
        rewards: dict[str, Any] = {
            "xp": xp_earned,
            "coins": coins_earned,
            "keys": 1,
            "badges": [badge],
            "title": title,
        }
        session.rewards_json = rewards

        user.xp = (user.xp or 0) + xp_earned
        user.coins = (user.coins or 0) + coins_earned

        newly_unlocked: list[str] = []
        all_worlds = await self.repo.list_worlds()
        unlocked_ids = await self.repo.get_user_unlock_ids(user.id)
        next_world = next(
            (w for w in all_worlds if w.order_index == order_index + 1),
            None,
        )
        if next_world is not None and next_world.id not in unlocked_ids:
            await self.repo.add_unlock(WorldUnlock(
                user_id=user.id,
                world_id=next_world.id,
                unlocked_at=utc_now(),
            ))
            newly_unlocked.append(next_world.title)

        from app.repositories.dashboard_repository import DashboardRepository
        dash = DashboardRepository(self.db)
        from app.models.daily_logic_progress import DailyLogicProgress
        from sqlalchemy import select as _select
        today = utc_now().date()
        progress_result = await self.db.execute(
            _select(DailyLogicProgress).where(
                DailyLogicProgress.user_id == user.id,
                DailyLogicProgress.progress_date == today,
            )
        )
        progress_row = progress_result.scalar_one_or_none()
        if progress_row is None:
            self.db.add(
                DailyLogicProgress(
                    user_id=user.id,
                    progress_date=today,
                    xp_earned=xp_earned,
                    coins_earned=coins_earned,
                )
            )
        else:
            progress_row.xp_earned = int(progress_row.xp_earned or 0) + xp_earned
            progress_row.coins_earned = int(progress_row.coins_earned or 0) + coins_earned

        review = await review_code(
            persona=WorkspacePersona.INTERVIEWER,
            language=language.value,
            code=payload.code,
            execution=execution,
            time_complexity="O(n)",
        )
        await self.db.commit()

        return EscapeVictoryResponse(
            xp_earned=xp_earned,
            coins_earned=coins_earned,
            keys_earned=1,
            badges=[badge],
            title=title,
            newly_unlocked_worlds=newly_unlocked,
            execution_status=execution.status,
            review_summary=review.summary,
            source=review.source,
        )

    async def use_hint(self, user: User, session_id: int, payload: HintRequest) -> HintResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.status != EscapeRoomStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Session is no longer active.")
        if int(session.hints_remaining or 0) <= 0:
            raise HTTPException(status_code=400, detail="No hint tokens remaining.")

        hints_used_json: list = list(session.hints_used_json or [])
        room_hints = [h for h in hints_used_json if isinstance(h, dict) and h.get("room") == payload.room]
        hint_level = min(3, len(room_hints) + 1)

        config = dict(session.world.rooms_config_json or {})
        context = str(config.get(f"room{payload.room}", {}).get("prompt", ""))
        clue, source = await escape_room_ai.generate_hint(payload.room, hint_level, context)

        hints_used_json.append({"room": payload.room, "level": hint_level, "at": utc_now().isoformat()})
        session.hints_used_json = hints_used_json
        session.hints_remaining = int(session.hints_remaining or 0) - 1
        session.hints_used = int(session.hints_used or 0) + 1
        await self.db.commit()

        return HintResponse(
            clue=clue,
            hint_level=hint_level,
            hints_remaining=session.hints_remaining,
            source=source,  # type: ignore[arg-type]
        )

    async def guide_turn(self, user: User, session_id: int, payload: GuideRequest) -> GuideResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.status != EscapeRoomStatus.ACTIVE:
            raise HTTPException(status_code=400, detail="Session is no longer active.")

        config = dict(session.world.rooms_config_json or {})
        room = int(session.current_room or 1)
        context = str(config.get(f"room{room}", {}).get("prompt", ""))
        reply, source = await escape_room_ai.socratic_guide(room, payload.message, context)
        return GuideResponse(reply=reply, source=source)  # type: ignore[arg-type]
