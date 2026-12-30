"""Admin Panel service: platform overview, user management, problem/achievement CRUD."""

from __future__ import annotations

from fastapi import HTTPException, status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.achievement import Achievement
from app.models.enums import EscapeRoomStatus, MockInterviewStatus, ProblemDifficulty, UserRole
from app.models.problem import Problem
from app.repositories.admin_repository import AdminRepository
from app.schemas.admin import (
    AchievementCreateRequest,
    AchievementUpdateRequest,
    PlatformOverview,
    ProblemCreateRequest,
    ProblemUpdateRequest,
    RoleUpdateRequest,
    UserAdminItem,
    UserListResponse,
)


class AdminService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AdminRepository(db)

    async def get_overview(self) -> PlatformOverview:
        from app.models.escape_room_session import EscapeRoomSession
        from app.models.logic_replay import LogicReplay
        from app.models.mock_interview_session import MockInterviewSession
        from app.models.problem import Problem as P
        from app.models.user import User

        role_counts = await self.repo.count_users_by_role()
        total_users = sum(role_counts.values())
        total_problems = await self.repo.count_table(P)
        total_replays = await self.repo.count_table(LogicReplay)
        total_interviews = await self.repo.count_table(MockInterviewSession)
        total_escapes = await self.repo.count_table(EscapeRoomSession)
        active_week = await self.repo.count_active_users_this_week()
        return PlatformOverview(
            total_users=total_users,
            students=role_counts.get("student", 0),
            mentors=role_counts.get("mentor", 0),
            admins=role_counts.get("admin", 0),
            total_problems=total_problems,
            total_replays=total_replays,
            total_interviews=total_interviews,
            total_escapes=total_escapes,
            active_users_this_week=active_week,
        )

    async def list_users(self, search: str | None) -> UserListResponse:
        users = await self.repo.list_users(search)
        return UserListResponse(items=[UserAdminItem.model_validate(u) for u in users])

    async def update_role(self, user_id: int, payload: RoleUpdateRequest) -> UserAdminItem:
        user = await self.repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found.")
        if payload.role != UserRole.ADMIN and user.role == UserRole.ADMIN:
            admin_count = await self.repo.count_admins()
            if admin_count <= 1:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="Cannot demote the last admin.",
                )
        user.role = payload.role
        await self.db.commit()
        return UserAdminItem.model_validate(user)

    async def create_problem(self, payload: ProblemCreateRequest) -> dict:
        existing = await self.repo.get_problem_by_slug(payload.slug)
        if existing is not None:
            raise HTTPException(status_code=409, detail="A problem with this slug already exists.")
        problem = Problem(
            slug=payload.slug,
            title=payload.title,
            difficulty=payload.difficulty,
            pattern_category=payload.pattern_category,
            topic=payload.topic,
            languages=payload.languages,
            description=payload.description,
            constraints=payload.constraints,
            examples=payload.examples,
            starter_templates=payload.starter_templates,
            test_cases=payload.test_cases,
            is_published=payload.is_published,
        )
        await self.repo.add_problem(problem)
        await self.db.commit()
        await self.db.refresh(problem)
        return {"id": problem.id, "slug": problem.slug, "title": problem.title}

    async def update_problem(self, problem_id: int, payload: ProblemUpdateRequest) -> dict:
        problem = await self.repo.get_problem_by_id(problem_id)
        if problem is None:
            raise HTTPException(status_code=404, detail="Problem not found.")
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(problem, field, value)
        await self.db.commit()
        return {"id": problem.id, "slug": problem.slug, "title": problem.title}

    async def delete_problem(self, problem_id: int) -> None:
        problem = await self.repo.get_problem_by_id(problem_id)
        if problem is None:
            raise HTTPException(status_code=404, detail="Problem not found.")
        await self.db.delete(problem)
        await self.db.commit()

    async def create_achievement(self, payload: AchievementCreateRequest) -> dict:
        existing = await self.repo.get_achievement_by_slug(payload.slug)
        if existing is not None:
            raise HTTPException(status_code=409, detail="Achievement with this slug already exists.")
        achievement = Achievement(
            slug=payload.slug,
            name=payload.name,
            description=payload.description,
            category=payload.category,
            icon=payload.icon,
            xp_reward=payload.xp_reward,
            coin_reward=payload.coin_reward,
            title_reward=payload.title_reward,
            criteria_json=payload.criteria_json,
            is_active=payload.is_active,
        )
        await self.repo.add_achievement(achievement)
        await self.db.commit()
        await self.db.refresh(achievement)
        return {"id": achievement.id, "slug": achievement.slug, "name": achievement.name}

    async def update_achievement(self, achievement_id: int, payload: AchievementUpdateRequest) -> dict:
        achievement = await self.repo.get_achievement_by_id(achievement_id)
        if achievement is None:
            raise HTTPException(status_code=404, detail="Achievement not found.")
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(achievement, field, value)
        await self.db.commit()
        return {"id": achievement.id, "slug": achievement.slug, "name": achievement.name}
