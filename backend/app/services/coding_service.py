"""Coding Workspace service: custom problems, solution reveal, library, AI mentor."""

from __future__ import annotations

import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CATEGORY_HINT_GUIDANCE
from app.models.enums import ProblemDifficulty, ProgrammingLanguage
from app.models.problem import Problem
from app.models.user import User
from app.models.user_code_item import UserCodeItem
from app.models.workspace_session import WorkspaceSession
from app.repositories.coding_repository import CodingRepository
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.coding import (
    CodeItemCreateRequest,
    CodeItemResponse,
    CustomProblemCreateRequest,
    CustomProblemCreateResponse,
    MentorRequest,
    MentorResponse,
    SolutionRevealResponse,
)
from app.schemas.workspace import WorkspaceSessionResponse
from app.services import ai_json
from app.services.workspace_service import WorkspaceService


def _string_list(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


class CodingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CodingRepository(db)
        self.workspace_service = WorkspaceService(db)
        self.workspace_repo = WorkspaceRepository(db)
        self.dashboard_repo = DashboardRepository(db)

    async def create_custom_problem(
        self,
        user: User,
        payload: CustomProblemCreateRequest,
    ) -> CustomProblemCreateResponse:
        slug = f"custom-{user.id}-{uuid.uuid4().hex[:8]}"
        tests: list[dict[str, str]] = []
        if payload.sample_input is not None and payload.sample_output is not None:
            tests.append(
                {"input": payload.sample_input, "expected_output": payload.sample_output}
            )
        problem = Problem(
            slug=slug,
            title=payload.title.strip(),
            difficulty=ProblemDifficulty.EASY,
            pattern_category="Custom",
            topic="Custom",
            languages=[payload.language],
            description=payload.description.strip(),
            constraints=[payload.constraints.strip()] if payload.constraints else [],
            examples=[
                {
                    "input": payload.sample_input or "(none provided)",
                    "output": payload.sample_output or "(derive from description)",
                    "explanation": "Author-provided sample",
                }
            ],
            starter_templates={payload.language: "# Write your solution here\n"},
            solution_code=None,
            tags=["custom", payload.language],
            test_cases=tests,
            is_custom=True,
            is_published=False,
            created_by=user.id,
        )
        await self.repo.add_problem(problem)
        await self.db.flush()

        session_response: WorkspaceSessionResponse = (
            await self.workspace_service.get_or_initialize_session(user, problem.id)
        )
        return CustomProblemCreateResponse(
            session=session_response,
            derived_tags=["custom"],
            derived_difficulty="easy",
        )

    async def reveal_solution(
        self,
        user: User,
        problem_id: int,
    ) -> SolutionRevealResponse:
        problem = await self.repo.get_visible_problem(problem_id, owner_id=user.id)
        if problem is None:
            raise HTTPException(status_code=404, detail="Problem not found.")
        solution = problem.solution_code
        if not solution:
            starters = problem.starter_templates if isinstance(problem.starter_templates, dict) else {}
            solution = starters.get("python") or (next(iter(starters.values())) if starters else "")
        if not solution:
            raise HTTPException(
                status_code=404,
                detail="No reference solution is stored for this problem yet.",
            )
        languages = _string_list(problem.languages) or ["python"]
        return SolutionRevealResponse(
            problem_id=problem.id,
            title=problem.title,
            language=languages[0],
            solution_code=str(solution),
            tags=_string_list(problem.tags),
        )

    async def list_library(self, user: User, kind: str | None) -> list[CodeItemResponse]:
        items = await self.repo.list_code_items(user.id, kind)
        return [
            CodeItemResponse(
                id=item.id,
                kind=item.kind,  # type: ignore[arg-type]
                problem_id=item.problem_id,
                title=item.title,
                language=item.language,
                code=item.code,
                tags=_string_list(item.tags),
            )
            for item in items
        ]

    async def create_library_item(
        self,
        user: User,
        payload: CodeItemCreateRequest,
    ) -> CodeItemResponse:
        item = UserCodeItem(
            user_id=user.id,
            kind=payload.kind,
            problem_id=payload.problem_id,
            title=payload.title.strip(),
            language=payload.language,
            code=payload.code,
            tags=list(payload.tags),
        )
        await self.repo.add_code_item(item)
        await self.db.commit()
        return CodeItemResponse(
            id=item.id,
            kind=payload.kind,
            problem_id=payload.problem_id,
            title=item.title,
            language=item.language,
            code=item.code,
            tags=list(payload.tags),
        )

    async def delete_library_item(self, user: User, item_id: int) -> None:
        item = await self.repo.get_code_item(user.id, item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Saved item not found.")
        await self.db.delete(item)
        await self.db.commit()

    async def build_mentor_response(
        self,
        user: User,
        payload: MentorRequest,
    ) -> MentorResponse:
        problem = None
        if payload.problem_id is not None:
            problem = await self.repo.get_visible_problem(payload.problem_id, owner_id=user.id)

        session_row: WorkspaceSession | None = None
        if problem is not None:
            session_row = await self.workspace_repo.get_session(user.id, problem.id)
        hints_used = int(session_row.hints_used or 0) if session_row else 0
        next_hint_level = min(6, hints_used + 1) if hints_used < 6 else None

        memory = await self.dashboard_repo.get_learning_memory(user.id)
        weak_patterns = _string_list(memory.weak_patterns) if memory else []

        similar_titles: list[str] = []
        related_concepts: list[str] = []
        complexity = "O(n)"
        if problem is not None:
            similar = await self.repo.similar_problems(problem)
            similar_titles = [p.title for p in similar]
            related_concepts = [problem.pattern_category, *_string_list(problem.tags)][:6]
            complexity = session_row.time_complexity if (
                session_row and session_row.time_complexity
            ) else "O(n)"

        code_excerpt = (payload.code or "").strip()[:400]
        guidance = next(iter(CATEGORY_HINT_GUIDANCE.values()))
        if problem is not None:
            for category, text in CATEGORY_HINT_GUIDANCE.items():
                if category.lower() in problem.topic.lower() or category.lower() in " ".join(
                    _string_list(problem.tags)
                ).lower():
                    guidance = text
                    break

        logic_fallback = (
            f"Your current approach should state the chosen pattern, the data it transforms, and "
            f"the invariant that keeps each step correct. {guidance}"
        )
        mistakes_fallback = weak_patterns[:3] or [
            "Restate the input/output contract before coding.",
            "Name the loop or branch invariant explicitly.",
        ]
        parsed = await ai_json.provider_call(
            "You are LogicLens, a coding mentor. Never include full solutions. "
            'Respond ONLY with JSON keys "logic_explanation", "mistakes" (list), '
            '"alternative_approach", "interview_questions" (list), "related_concepts" (list), '
            '"complexity", "practice_recommendations" (list).',
            (
                f"Problem: {problem.title if problem else 'custom/debug session'} — "
                f"{(problem.description if problem else 'learner-provided code')[:300]}. "
                f"Stage: {payload.stage or 'workspace'}. Code excerpt: {code_excerpt or 'none'}. "
                f"Weak patterns: {', '.join(weak_patterns) or 'none'}."
            ),
        )

        if parsed:
            logic = str(parsed.get("logic_explanation", "")).strip() or logic_fallback
            mistakes = [str(m) for m in parsed.get("mistakes", [])][:4] or mistakes_fallback
            alternative = str(parsed.get("alternative_approach", "")).strip() or None
            interview = [str(q) for q in parsed.get("interview_questions", [])][:4]
            concepts = [str(c) for c in parsed.get("related_concepts", [])][:6] or related_concepts
            complexity = str(parsed.get("complexity", complexity)).strip() or complexity
            practice = [str(p) for p in parsed.get("practice_recommendations", [])][:4]
            source = ai_json.select_provider()
        else:
            logic = logic_fallback
            mistakes = mistakes_fallback
            alternative = (
                "If the current approach stalls, solve the smallest example by hand, then map each "
                "hand step to one code step."
            )
            interview = [
                "Explain your approach in two sentences before writing code.",
                "State the time and space complexity of your solution.",
                "Walk through one failing edge case aloud.",
            ]
            concepts = related_concepts or ["pattern recognition", "edge-case handling"]
            practice = weak_patterns[:3] or ["Solve one beginner problem daily to lock the habit."]
            source = "fallback"

        return MentorResponse(
            logic_explanation=logic,
            mistakes=mistakes,
            next_hint_level=next_hint_level,
            complexity=complexity,
            alternative_approach=alternative,
            interview_questions=interview,
            related_concepts=concepts,
            similar_problems=similar_titles,
            practice_recommendations=practice,
            source=source,  # type: ignore[arg-type]
        )
