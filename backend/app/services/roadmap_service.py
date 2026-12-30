"""Personalized learning roadmap service computing staged unlock progression."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    CORE_PATTERNS_LOOKUP,
    ROADMAP_COMPLETED_MASTERY_PERCENT,
    ROADMAP_STAGE_PATTERNS,
    ROADMAP_STAGES,
    ROADMAP_UNLOCK_MASTERY_PERCENT,
)
from app.models.enums import ProblemStatus
from app.models.logic_dna import LogicDNA
from app.models.problem import Problem
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.problem_repository import ProblemRepository
from app.schemas.problems import (
    RoadmapNode,
    RoadmapProblemItem,
    RoadmapResponse,
)


def clamp_percent(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


def pattern_mastery_map(dna: LogicDNA | None) -> dict[str, float]:
    """Normalize logic_dna.skill_vector into canonical pattern -> mastery percent."""
    raw_vector: dict[str, Any] = dna.skill_vector if (dna and isinstance(dna.skill_vector, dict)) else {}
    mastered: dict[str, float] = {}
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
        mastered[canonical] = clamp_percent(score)
    return mastered


def canonical_pattern(name: str) -> str | None:
    return CORE_PATTERNS_LOOKUP.get(str(name).strip().lower())


def stage_linked_problems(stage: str, stage_patterns: tuple[str, ...], problems: list[Problem]) -> list[Problem]:
    pattern_set = {pattern.lower() for pattern in stage_patterns}
    linked: list[Problem] = []
    for problem in problems:
        if problem.topic.strip().lower() == stage.lower():
            linked.append(problem)
        elif str(problem.pattern_category).strip().lower() in pattern_set:
            linked.append(problem)
    return linked


class RoadmapService:
    """Computes the sequential concept roadmap with unlock states and mastery."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProblemRepository(db)
        self.dashboard_repo = DashboardRepository(db)

    async def get_roadmap(self, user: User) -> RoadmapResponse:
        dna = await self.dashboard_repo.get_logic_dna(user.id)
        mastery = pattern_mastery_map(dna)
        problems = await self.repo.get_published_problems()
        status_rows = await self.repo.get_user_status_rows(user.id)
        status_by_problem = {row.problem_id: row.status for row in status_rows}

        stage_infos: list[dict[str, Any]] = []
        for order, stage in enumerate(ROADMAP_STAGES):
            stage_patterns = ROADMAP_STAGE_PATTERNS.get(stage, ())
            linked = stage_linked_problems(stage, stage_patterns, problems)
            linked_ids = [problem.id for problem in linked]
            solved_count = sum(
                1
                for problem_id in linked_ids
                if status_by_problem.get(problem_id) == ProblemStatus.SOLVED
            )
            all_solved = bool(linked) and solved_count == len(linked)

            pattern_scores = [
                mastery[pattern] for pattern in stage_patterns if pattern in mastery
            ]
            if pattern_scores:
                stage_mastery = clamp_percent(sum(pattern_scores) / len(pattern_scores))
            elif linked:
                stage_mastery = clamp_percent(100.0 * solved_count / len(linked))
            else:
                stage_mastery = 0.0

            stage_infos.append(
                {
                    "order": order,
                    "topic": stage,
                    "mastery": stage_mastery,
                    "all_solved": all_solved,
                    "problems": linked,
                }
            )

        nodes: list[RoadmapNode] = []
        completed_count = 0
        unlocked_count = 0
        previous_qualifies = True  # stage 0 is always unlocked
        for info in stage_infos:
            if info["mastery"] >= ROADMAP_COMPLETED_MASTERY_PERCENT or info["all_solved"]:
                node_state = "completed"
                completed_count += 1
                unlocked_count += 1
            elif previous_qualifies or info["order"] == 0:
                node_state = "unlocked"
                unlocked_count += 1
            else:
                node_state = "locked"
            info["state"] = node_state

            problem_items = [
                RoadmapProblemItem(
                    id=problem.id,
                    slug=problem.slug,
                    title=problem.title,
                    difficulty=problem.difficulty.value,
                    pattern_category=problem.pattern_category,
                    topic=problem.topic,
                    status=(
                        status_by_problem.get(problem.id, ProblemStatus.UNSOLVED).value
                        if problem.id in status_by_problem
                        else ProblemStatus.UNSOLVED.value
                    ),
                    tags=[
                        str(tag)
                        for tag in (problem.tags if isinstance(problem.tags, list) else [])
                        if str(tag).strip()
                    ][:6],
                )
                for problem in info["problems"]
            ]
            nodes.append(
                RoadmapNode(
                    order=info["order"],
                    topic=info["topic"],
                    state=node_state,
                    mastery_percent=info["mastery"],
                    problems=problem_items,
                )
            )
            previous_qualifies = (
                info["mastery"] >= ROADMAP_UNLOCK_MASTERY_PERCENT or info["all_solved"]
            )

        current_topic = next(
            (node.topic for node in nodes if node.state == "unlocked"),
            None,
        )
        has_data = any(node.mastery_percent > 0.0 for node in nodes) or bool(status_rows)

        return RoadmapResponse(
            nodes=nodes,
            completed_count=completed_count,
            unlocked_count=unlocked_count,
            current_topic=current_topic,
            has_data=has_data,
        )
