"""Workspace orchestration service for the 3-stage LogicLens flow."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import BEGINNER_TOPICS, COMPLEXITY_OPTIONS, WORKSPACE_UNDERSTAND_MIN_FIELD_LENGTH
from app.core.security import utc_now
from app.models.enums import (
    ProblemStatus,
    ProgrammingLanguage,
    WorkspacePersona,
    WorkspaceStatus,
)
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.problem import Problem
from app.models.user import User
from app.models.user_problem_status import UserProblemStatus
from app.models.workspace_session import WorkspaceSession
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import (
    CoachMessageRequest,
    CoachTurnResponse,
    ExplainRequest,
    ExplainScorecardResponse,
    ExecutionResultResponse,
    PersonaUpdateRequest,
    RunCodeRequest,
    Stage1SubmitRequest,
    Stage2SubmitRequest,
    Stage2ValidationResponse,
    StageCorrection,
    SubmitPrompts,
    SubmitResultResponse,
    SubmitRequest,
    SocraticFeedbackResponse,
    UnderstandResultResponse,
    UnderstandSubmitRequest,
    WorkspaceHintResponse,
    WorkspaceProblemCard,
    WorkspaceSessionResponse,
)
from app.services import execution_service, persona_service
from app.services.card_service import CardService
from app.services.roadmap_service import canonical_pattern


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


def _string_list(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


class WorkspaceService:
    """Owns session state, stage gates, execution, and post-submit profile updates."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = WorkspaceRepository(db)
        self.dashboard_repo = DashboardRepository(db)

    async def _get_problem(self, problem_id: int, *, owner_id: int | None = None) -> Problem:
        problem = await self.repo.get_problem_by_id(problem_id, owner_id=owner_id)
        if problem is None or not (
            problem.is_published or (problem.is_custom and problem.created_by == owner_id)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Problem not found.",
            )
        return problem

    async def _get_or_create_session(self, user: User, problem: Problem) -> WorkspaceSession:
        session_row = await self.repo.get_session(user.id, problem.id)
        if session_row is None:
            session_row = WorkspaceSession(
                user_id=user.id,
                problem_id=problem.id,
                current_stage=1,
                persona=WorkspacePersona.SOCRATIC,
                language=user.preferred_language,
                hints_used=0,
                status=WorkspaceStatus.IN_PROGRESS,
            )
            await self.repo.add_session(session_row)
            await self.db.flush()
        return session_row

    def _problem_card(self, problem: Problem, language: ProgrammingLanguage) -> WorkspaceProblemCard:
        starters = problem.starter_templates if isinstance(problem.starter_templates, dict) else {}
        starter = starters.get(language.value) or (next(iter(starters.values())) if starters else None)
        raw_tests = problem.test_cases if isinstance(problem.test_cases, list) else []
        test_cases = [
            {
                "input": str(case.get("input", "")),
                "expected_output": str(case.get("expected_output", "")),
            }
            for case in raw_tests
            if isinstance(case, dict)
        ]
        languages = [str(item) for item in (problem.languages or [])]
        examples = [
            dict(item)
            for item in (problem.examples if isinstance(problem.examples, list) else [])
            if isinstance(item, dict)
        ]
        constraints = _string_list(problem.constraints)
        return WorkspaceProblemCard(
            id=problem.id,
            slug=problem.slug,
            title=problem.title,
            difficulty=problem.difficulty.value,
            pattern_category=problem.pattern_category,
            topic=problem.topic,
            languages=languages,
            description=problem.description,
            constraints=constraints,
            examples=examples,
            starter_template=str(starter) if starter else None,
            test_cases=test_cases,
            tags=_string_list(problem.tags),
            is_custom=bool(problem.is_custom),
            has_solution=bool(problem.solution_code),
        )

    def _session_response(
        self,
        session_row: WorkspaceSession,
        problem: Problem,
    ) -> WorkspaceSessionResponse:
        steps = _string_list(session_row.algorithm_steps_json)
        return WorkspaceSessionResponse(
            session_id=session_row.id,
            problem=self._problem_card(problem, session_row.language),
            current_stage=session_row.current_stage,
            understand_passed=bool(session_row.understand_passed),
            explain_unlocked=session_row.stage1_unlocked_explain,
            stage2_unlocked=session_row.stage2_unlocked,
            stage3_unlocked=session_row.stage3_unlocked,
            persona=session_row.persona.value,
            language=session_row.language.value,
            hints_used=session_row.hints_used,
            status=session_row.status.value,
            pattern_choice=session_row.pattern_choice,
            data_structure_choice=session_row.data_structure_choice,
            approach_choice=session_row.approach_choice,
            explanation_text=session_row.explanation_text,
            algorithm_steps=steps or None,
            pseudocode=session_row.pseudocode,
            time_complexity=session_row.time_complexity,
            space_complexity=session_row.space_complexity,
            last_code=session_row.last_code,
        )

    async def get_or_initialize_session(
        self,
        user: User,
        problem_id: int,
    ) -> WorkspaceSessionResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self.repo.get_session(user.id, problem.id)
        if session_row is None:
            session_row = WorkspaceSession(
                user_id=user.id,
                problem_id=problem.id,
                current_stage=1,
                persona=WorkspacePersona.SOCRATIC,
                language=user.preferred_language,
                hints_used=0,
                status=WorkspaceStatus.IN_PROGRESS,
            )
            await self.repo.add_session(session_row)
            await self.db.commit()
            await self.db.refresh(session_row)
        return self._session_response(session_row, problem)

    async def update_persona(
        self,
        user: User,
        problem_id: int,
        payload: PersonaUpdateRequest,
    ) -> WorkspaceSessionResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)
        session_row.persona = WorkspacePersona(payload.persona)
        await self.db.commit()
        return self._session_response(session_row, problem)

    async def submit_understand(
        self,
        user: User,
        problem_id: int,
        payload: UnderstandSubmitRequest,
    ) -> UnderstandResultResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)

        fields = {
            "input_desc": payload.input_desc.strip(),
            "output_desc": payload.output_desc.strip(),
            "constraints_desc": payload.constraints_desc.strip(),
            "objective_desc": payload.objective_desc.strip(),
        }
        gentle_pass = all(
            len(value) >= WORKSPACE_UNDERSTAND_MIN_FIELD_LENGTH for value in fields.values()
        )

        ai_pass, ai_message = await persona_service.evaluate_understanding(
            input_desc=fields["input_desc"],
            output_desc=fields["output_desc"],
            constraints_desc=fields["constraints_desc"],
            objective_desc=fields["objective_desc"],
            problem_description=problem.description,
        )
        source = "fallback"
        passed = gentle_pass
        if ai_pass is not None:
            passed = ai_pass and gentle_pass
            source = "gemini" if persona_service._select_provider() == "gemini" else "openai"

        if passed:
            session_row.understand_passed = True
            session_row.understand_json = dict(fields)
            session_row.current_stage = max(session_row.current_stage, 2)
            message = ai_message or (
                "Problem understanding confirmed — input, output, constraints, and objective are "
                "clear. The Approach stage is unlocked."
            )
            correction = None
        else:
            session_row.understand_json = dict(fields)
            message = ai_message or (
                "Your understanding needs more detail before moving on — see the correction notes."
            )
            correction_raw = await persona_service.correction_feedback(
                "understand",
                " | ".join(f"{key}: {value}" for key, value in fields.items()),
            )
            correction = StageCorrection(**correction_raw)

        await self.db.commit()
        return UnderstandResultResponse(
            passed=passed,
            message=message,
            correction=correction,
            source=source,  # type: ignore[arg-type]
        )

    async def use_workspace_hint(
        self,
        user: User,
        problem_id: int,
        stage: int | None,
        level: int | None = None,
    ) -> WorkspaceHintResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)

        stage = stage if stage is not None else int(session_row.current_stage or 1)
        stage = max(1, min(4, stage))
        hints_used_json: list = list(session_row.hints_used_json or [])
        stage_hints = [h for h in hints_used_json if isinstance(h, dict) and h.get("stage") == stage]
        resolved_level = level if level is not None else min(6, len(stage_hints) + 1)

        context = f"{problem.title} ({problem.pattern_category}); {problem.description[:180]}"
        clue, source = await persona_service.progressive_hint(stage, resolved_level, context)

        hints_used_json.append(
            {"stage": stage, "level": resolved_level, "at": utc_now().isoformat()}
        )
        session_row.hints_used_json = hints_used_json
        session_row.hints_used = int(session_row.hints_used or 0) + 1
        await self.db.commit()

        return WorkspaceHintResponse(
            clue=clue,
            level=resolved_level,
            hints_used=session_row.hints_used,
            source=source,  # type: ignore[arg-type]
        )

    async def submit_stage1(
        self,
        user: User,
        problem_id: int,
        payload: Stage1SubmitRequest,
    ) -> SocraticFeedbackResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)
        if not session_row.understand_passed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Complete the Understand stage (input/output/constraints/objective) first.",
            )

        canonical = canonical_pattern(payload.pattern)
        session_row.pattern_choice = canonical or payload.pattern.strip()
        session_row.data_structure_choice = payload.data_structure.strip()
        session_row.approach_choice = payload.approach.strip()
        session_row.stage1_unlocked_explain = True
        session_row.current_stage = max(session_row.current_stage, 1)

        message, question, source = await persona_service.get_socratic_feedback(
            persona=session_row.persona,
            stage=1,
            pattern_choice=session_row.pattern_choice,
            data_structure_choice=session_row.data_structure_choice,
        )
        await self.db.commit()
        return SocraticFeedbackResponse(
            message=message,
            question=question,
            source=source,  # type: ignore[arg-type]
            persona=session_row.persona.value,
        )

    async def submit_explain(
        self,
        user: User,
        problem_id: int,
        payload: ExplainRequest,
    ) -> ExplainScorecardResponse:
        problem = await self._get_problem(problem_id)
        session_row = await self._get_or_create_session(user, problem)
        if not session_row.stage1_unlocked_explain:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Complete Stage 1 (Pattern Recognition) before the explanation gate.",
            )

        scorecard = await persona_service.score_explanation(
            persona=session_row.persona,
            explanation_text=payload.explanation_text,
            pattern_choice=session_row.pattern_choice,
            data_structure_choice=session_row.data_structure_choice,
            topic=problem.topic,
        )
        session_row.explanation_text = payload.explanation_text.strip()
        session_row.explanation_score_json = {
            key: value for key, value in scorecard.items() if key != "feedback"
        }
        if scorecard["passed"]:
            session_row.stage2_unlocked = True
            session_row.current_stage = max(session_row.current_stage, 3)
        else:
            scorecard["correction"] = await persona_service.correction_feedback(
                "explain",
                f"pattern={session_row.pattern_choice}; explanation={session_row.explanation_text or payload.explanation_text[:200]}",
            )
        await self.db.commit()

        correction_raw = scorecard.get("correction")
        return ExplainScorecardResponse(
            logic_quality=float(scorecard["logic_quality"]),
            completeness=float(scorecard["completeness"]),
            missing_edge_cases=float(scorecard["missing_edge_cases"]),
            confidence=float(scorecard["confidence"]),
            passed=bool(scorecard["passed"]),
            feedback=str(scorecard["feedback"]),
            correction=StageCorrection(**correction_raw) if correction_raw else None,
            source=str(scorecard["source"]),  # type: ignore[arg-type]
        )

    async def submit_stage2(
        self,
        user: User,
        problem_id: int,
        payload: Stage2SubmitRequest,
    ) -> Stage2ValidationResponse:
        problem = await self._get_problem(problem_id)
        session_row = await self._get_or_create_session(user, problem)
        if not session_row.stage2_unlocked:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Pass the Explain My Thinking gate before submitting an algorithm.",
            )

        issues: list[str] = []
        steps = [step.strip() for step in payload.algorithm_steps if step.strip()]
        if not steps:
            issues.append("At least one algorithm step is required.")
        if len(payload.pseudocode.strip()) < 10:
            issues.append("Pseudocode must describe at least a few lines of the plan.")
        if payload.time_complexity not in COMPLEXITY_OPTIONS:
            issues.append("Time complexity must be chosen from the allowed list.")
        if payload.space_complexity not in COMPLEXITY_OPTIONS:
            issues.append("Space complexity must be chosen from the allowed list.")

        if issues:
            correction_raw = await persona_service.correction_feedback(
                "pseudocode",
                "; ".join(issues) + f"; pseudocode={payload.pseudocode[:200]}",
            )
            return Stage2ValidationResponse(
                valid=False,
                issues=issues,
                feedback="Fix the highlighted issues before unlocking the coding stage.",
                correction=StageCorrection(**correction_raw),
                source="fallback",
            )

        session_row.algorithm_steps_json = steps
        session_row.pseudocode = payload.pseudocode.strip()
        session_row.time_complexity = payload.time_complexity
        session_row.space_complexity = payload.space_complexity
        session_row.stage3_unlocked = True
        session_row.current_stage = max(session_row.current_stage, 4)

        message, question, source = await persona_service.get_socratic_feedback(
            persona=session_row.persona,
            stage=2,
            pattern_choice=session_row.pattern_choice,
            data_structure_choice=session_row.data_structure_choice,
        )
        await self.db.commit()
        return Stage2ValidationResponse(
            valid=True,
            issues=[],
            feedback=f"{message} {question}",
            source=source,  # type: ignore[arg-type]
        )

    async def coach_turn(
        self,
        user: User,
        problem_id: int,
        payload: CoachMessageRequest,
    ) -> CoachTurnResponse:
        problem = await self._get_problem(problem_id)
        session_row = await self._get_or_create_session(user, problem)
        if payload.persona is not None:
            session_row.persona = WorkspacePersona(payload.persona)

        session_row.hints_used += 1
        reply, source = await persona_service.coach_reply(
            persona=session_row.persona,
            message=payload.message,
            stage=session_row.current_stage,
            pattern_choice=session_row.pattern_choice,
            hints_used=session_row.hints_used,
        )
        await self.db.commit()
        return CoachTurnResponse(
            reply=reply,
            hints_used=session_row.hints_used,
            source=source,  # type: ignore[arg-type]
        )

    async def run_code(
        self,
        user: User,
        problem_id: int,
        payload: RunCodeRequest,
    ) -> ExecutionResultResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)
        language = ProgrammingLanguage(payload.language) if payload.language else session_row.language
        session_row.language = language
        session_row.last_code = payload.code

        raw_tests = (
            [{"input": payload.stdin, "expected_output": ""}]
            if payload.stdin is not None
            else problem.test_cases
        )
        result = await execution_service.run_execution(
            language=language,
            code=payload.code,
            raw_tests=raw_tests,
            full_suite=False,
        )
        await self.db.commit()
        return result

    async def submit_code(
        self,
        user: User,
        problem_id: int,
        payload: SubmitRequest,
    ) -> SubmitResultResponse:
        problem = await self._get_problem(problem_id, owner_id=user.id)
        session_row = await self._get_or_create_session(user, problem)
        language = ProgrammingLanguage(payload.language) if payload.language else session_row.language
        session_row.language = language
        session_row.last_code = payload.code

        execution = await execution_service.run_execution(
            language=language,
            code=payload.code,
            raw_tests=problem.test_cases,
            full_suite=True,
        )
        accepted = execution.status == "accepted" and execution.total > 0
        session_row.status = (
            WorkspaceStatus.COMPLETED if accepted else WorkspaceStatus.IN_PROGRESS
        )

        status_row = await self.repo.get_user_problem_status(user.id, problem.id)
        if status_row is None:
            status_row = UserProblemStatus(
                user_id=user.id,
                problem_id=problem.id,
                status=ProblemStatus.SOLVED if accepted else ProblemStatus.IN_PROGRESS,
                attempts_count=1,
                last_attempt_at=utc_now(),
            )
            await self.repo.add_user_problem_status(status_row)
        else:
            status_row.attempts_count += 1
            status_row.status = (
                ProblemStatus.SOLVED if accepted else ProblemStatus.IN_PROGRESS
            )
            status_row.last_attempt_at = utc_now()

        memory = await self.dashboard_repo.get_learning_memory(user.id)
        dna = await self.dashboard_repo.get_logic_dna(user.id)
        pattern = canonical_pattern(str(problem.pattern_category)) or str(problem.pattern_category)

        if accepted:
            self._apply_dna_gains(dna, session_row=session_row)
            self._apply_memory_gains(memory, pattern=pattern)
        else:
            self._apply_memory_weakness(memory, pattern=pattern, hints=session_row.hints_used)

        review = await persona_service.review_code(
            persona=session_row.persona,
            language=language.value,
            code=payload.code,
            execution=execution,
            time_complexity=session_row.time_complexity,
        )

        card_service = CardService(self.db)
        await self.db.flush()
        newly_unlocked_cards = await card_service.evaluate_and_record_unlocks(
            user,
            commit=False,
        )

        learning = persona_service.learning_feedback_lists(
            execution=execution,
            review=review,
            pattern=canonical_pattern(str(problem.pattern_category)) or str(problem.pattern_category),
            topic=str(problem.topic),
            difficulty=str(problem.difficulty.value),
        )
        chosen_canonical = canonical_pattern(str(session_row.pattern_choice or ""))
        if chosen_canonical and chosen_canonical not in learning["concepts_to_revise"]:
            learning["concepts_to_revise"].insert(0, chosen_canonical)  # type: ignore[union-attr]

        if accepted:
            evaluation_status = "accepted"
            verdict_summary = f"All {execution.total} test case(s) passed — solution accepted."
        elif execution.total > 0 and (execution.passed / execution.total) >= 0.5:
            evaluation_status = "partial"
            verdict_summary = (
                f"Partially correct: {execution.passed}/{execution.total} case(s) passed — the core "
                "approach works; fix the remaining edge behavior."
            )
        elif review.logic.score >= 60.0:
            evaluation_status = "partial"
            verdict_summary = (
                "Partially correct: the algorithmic approach is sound (logic review "
                f"{review.logic.score:.1f}/100); reconcile the failing case behavior."
            )
        else:
            evaluation_status = "rejected"
            verdict_summary = "Not yet passing — revisit the flagged mistakes and resubmit."
        session_row.evaluation_status = evaluation_status

        await self.db.commit()
        return SubmitResultResponse(
            execution=execution,
            review=review,
            session_status=session_row.status,
            problem_status=status_row.status.value,
            evaluation_status=evaluation_status,  # type: ignore[arg-type]
            verdict_summary=verdict_summary,
            strengths=list(learning["strengths"]),  # type: ignore[arg-type]
            mistakes=list(learning["mistakes"]),  # type: ignore[arg-type]
            suggestions=list(learning["suggestions"]),  # type: ignore[arg-type]
            concepts_to_revise=list(learning["concepts_to_revise"]),  # type: ignore[arg-type]
            difficulty_rating=learning["difficulty_rating"],  # type: ignore[arg-type]
            newly_unlocked_cards=newly_unlocked_cards,
            prompts=SubmitPrompts(
                view_replay=accepted,
                write_journal=accepted,
            ),
        )

    def _apply_dna_gains(self, dna: LogicDNA | None, *, session_row: WorkspaceSession) -> None:
        if dna is None:
            return
        dna.pattern_recognition_score = _clamp(dna.pattern_recognition_score + 8.0)
        dna.decomposition_score = _clamp(dna.decomposition_score + 6.0)
        if session_row.explanation_text:
            dna.edge_case_score = _clamp(dna.edge_case_score + 4.0)
        if session_row.time_complexity:
            dna.complexity_intuition_score = _clamp(dna.complexity_intuition_score + 6.0)
        dna.consistency_score = _clamp(dna.consistency_score + 4.0)

        vector: dict[str, Any] = (
            dict(dna.skill_vector) if isinstance(dna.skill_vector, dict) else {}
        )
        canonical = canonical_pattern(str(session_row.pattern_choice or ""))
        if canonical:
            current = vector.get(canonical, 0)
            current_value = (
                float(current)
                if isinstance(current, (int, float))
                else float(current.get("mastery", 0)) if isinstance(current, dict) else 0.0
            )
            vector[canonical] = _clamp(current_value + 10.0)
        dna.skill_vector = vector

    def _apply_memory_gains(self, memory: LearningMemory | None, *, pattern: str) -> None:
        if memory is None:
            return
        strong = _string_list(memory.strong_patterns)
        weak = _string_list(memory.weak_patterns)
        if pattern not in strong:
            strong.append(pattern)
        if pattern in weak:
            weak.remove(pattern)
        memory.strong_patterns = strong[:6]
        memory.weak_patterns = weak[:6]
        memory.hint_dependency_score = _clamp(
            0.7 * float(memory.hint_dependency_score)
            + 0.3 * min(100.0, 10.0 * max(0, 1))
        )

    def _apply_memory_weakness(
        self,
        memory: LearningMemory | None,
        *,
        pattern: str,
        hints: int,
    ) -> None:
        if memory is None:
            return
        weak = _string_list(memory.weak_patterns)
        strong = _string_list(memory.strong_patterns)
        if pattern not in weak:
            weak.insert(0, pattern)
        if pattern in strong:
            strong.remove(pattern)
        memory.weak_patterns = weak[:6]
        memory.strong_patterns = strong[:6]
        memory.hint_dependency_score = _clamp(
            0.7 * float(memory.hint_dependency_score) + 0.3 * min(100.0, 10.0 * hints)
        )
