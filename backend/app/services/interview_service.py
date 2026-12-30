"""AI Mock Interview service: session lifecycle, turn routing, and scorecard."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CORE_PATTERNS_LOOKUP
from app.core.security import ensure_utc, utc_now
from app.models.enums import MockInterviewStatus, ProblemDifficulty, WorkspacePersona
from app.models.mock_interview_session import MockInterviewSession
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.interview_repository import InterviewRepository
from app.schemas.interview import (
    InterviewDetailResponse,
    InterviewListResponse,
    InterviewScorecard,
    InterviewSessionSummary,
    InterviewStartRequest,
    InterviewTurnRequest,
    InterviewTurnResponse,
    TranscriptMessage,
)
from app.services import ai_json
from app.services.roadmap_service import pattern_mastery_map

_NO_CODE = ai_json.NO_CODE_GUARDRAIL

_SYSTEM_BASE = (
    "You are an AI technical interview coach for LogicLens. "
    + _NO_CODE
    + " Respond ONLY with the requested JSON keys."
)

_PERSONA_TONE: dict[WorkspacePersona, str] = {
    WorkspacePersona.TEACHER: "Warm and explanatory.",
    WorkspacePersona.INTERVIEWER: "Professional and probing like a FAANG interviewer.",
    WorkspacePersona.SOCRATIC: "Purely question-based, Socratic style.",
    WorkspacePersona.GAME_MASTER: "Playful quest framing.",
}

_PROBE_THEMES = [
    "edge cases and boundary conditions",
    "brute-force versus optimal time complexity",
    "data structure trade-offs and memory usage",
    "code testing and verification strategy",
    "communication and explanation clarity",
]

_FALLBACK_QUESTIONS = [
    "What edge cases would you check first before writing any code?",
    "Walk me through the brute-force approach and its time complexity.",
    "Why is {data_structure} the right choice over a plain array here?",
    "What is the worst-case input for your current approach?",
    "How would you test this in a real interview setting?",
]

_SCORE_KEYWORDS: dict[str, list[str]] = {
    "communication": ["explain", "walk", "describe", "because", "means", "reason"],
    "logic": ["invariant", "loop", "condition", "base case", "recursive", "if", "while"],
    "algorithm_selection": ["pattern", "window", "hash", "binary search", "sort", "graph", "dp"],
    "data_structures": ["array", "map", "set", "stack", "queue", "tree", "linked", "heap"],
    "optimization": ["o(n", "o(log", "o(1", "complexity", "optimal", "bottleneck", "trade"],
    "confidence": ["i would", "i think", "i know", "my approach", "i chose"],
}


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


def _session_summary(session: MockInterviewSession) -> InterviewSessionSummary:
    problem = session.problem
    transcript: list[Any] = session.transcript_json if isinstance(session.transcript_json, list) else []
    student_turns = sum(1 for msg in transcript if isinstance(msg, dict) and msg.get("role") == "student")
    scores = session.scores_json if isinstance(session.scores_json, dict) else {}
    return InterviewSessionSummary(
        id=session.id,
        problem_id=session.problem_id,
        problem_title=problem.title if problem else "Deleted problem",
        problem_pattern=problem.pattern_category if problem else "",
        problem_difficulty=session.difficulty.value,
        persona=session.persona.value,  # type: ignore[arg-type]
        status=session.status.value,  # type: ignore[arg-type]
        started_at=ensure_utc(session.started_at),
        completed_at=ensure_utc(session.completed_at) if session.completed_at else None,
        turns=student_turns,
        overall_score=_clamp(float(scores.get("overall", 0.0))) if scores else None,
    )


def _transcript_messages(raw: list[Any]) -> list[TranscriptMessage]:
    messages: list[TranscriptMessage] = []
    for msg in raw:
        if not isinstance(msg, dict):
            continue
        try:
            messages.append(
                TranscriptMessage(
                    role=msg["role"],
                    text=str(msg.get("text", "")),
                    at=msg["at"],
                )
            )
        except (KeyError, ValueError):
            pass
    return messages


def _detail(session: MockInterviewSession) -> InterviewDetailResponse:
    scores_raw = session.scores_json if isinstance(session.scores_json, dict) else None
    scorecard = None
    if scores_raw:
        try:
            scorecard = InterviewScorecard(
                communication=_clamp(float(scores_raw.get("communication", 0))),
                logic=_clamp(float(scores_raw.get("logic", 0))),
                algorithm_selection=_clamp(float(scores_raw.get("algorithm_selection", 0))),
                data_structures=_clamp(float(scores_raw.get("data_structures", 0))),
                optimization=_clamp(float(scores_raw.get("optimization", 0))),
                confidence=_clamp(float(scores_raw.get("confidence", 0))),
                overall=_clamp(float(scores_raw.get("overall", 0))),
                strengths=list(scores_raw.get("strengths", [])),
                improvements=list(scores_raw.get("improvements", [])),
            )
        except (TypeError, ValueError):
            scorecard = None

    return InterviewDetailResponse(
        summary=_session_summary(session),
        transcript=_transcript_messages(
            session.transcript_json if isinstance(session.transcript_json, list) else []
        ),
        scorecard=scorecard,
        feedback_summary=session.feedback_summary,
        readiness_delta=float(session.readiness_delta or 0.0),
        source=str(scores_raw.get("source", "fallback")) if scores_raw else "fallback",  # type: ignore[arg-type]
    )


def _fallback_heuristic_scores(transcript: list[dict[str, Any]]) -> dict[str, Any]:
    student_texts = " ".join(
        str(msg.get("text", "")).lower()
        for msg in transcript
        if isinstance(msg, dict) and msg.get("role") == "student"
    )
    turn_count = sum(1 for msg in transcript if isinstance(msg, dict) and msg.get("role") == "student")
    scores: dict[str, float] = {}
    for dim, keywords in _SCORE_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in student_texts)
        base = 50.0 + (hits / max(1, len(keywords))) * 40.0
        volume_bonus = min(10.0, turn_count * 2.5)
        scores[dim] = _clamp(base + volume_bonus)

    overall = _clamp(sum(scores.values()) / 6)
    strengths: list[str] = []
    improvements: list[str] = []
    for dim, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        label = dim.replace("_", " ").title()
        if score >= 60.0:
            strengths.append(f"{label} — clear reasoning detected in your responses.")
        else:
            improvements.append(f"{label} — elaborate more with invariants and trade-off reasoning.")

    return {
        **scores,
        "overall": overall,
        "strengths": strengths[:3],
        "improvements": improvements[:3],
        "source": "fallback",
    }


class InterviewService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = InterviewRepository(db)
        self.dash_repo = DashboardRepository(db)

    async def _pick_problem(
        self,
        user: User,
        problem_id: int | None,
        difficulty: ProblemDifficulty | None,
    ):
        if problem_id is not None:
            problem = await self.repo.get_problem_by_id(problem_id)
            if problem is None:
                raise HTTPException(status_code=404, detail="Problem not found.")
            return problem

        candidates = await self.repo.list_published_problems(difficulty)
        if not candidates:
            raise HTTPException(status_code=404, detail="No published problems available.")

        solved_ids = await self.repo.get_solved_problem_ids(user.id)
        memory = await self.dash_repo.get_learning_memory(user.id)
        weak_patterns: set[str] = set()
        for item in (memory.weak_patterns if memory else None) or []:
            if isinstance(item, str):
                canonical = CORE_PATTERNS_LOOKUP.get(item.strip().lower())
                if canonical:
                    weak_patterns.add(canonical)

        unsolved_weak = [
            p for p in candidates
            if p.id not in solved_ids and p.pattern_category in weak_patterns
        ]
        unsolved_any = [p for p in candidates if p.id not in solved_ids]
        return (unsolved_weak or unsolved_any or candidates)[0]

    async def start(self, user: User, payload: InterviewStartRequest) -> InterviewDetailResponse:
        difficulty_enum = (
            ProblemDifficulty(payload.difficulty) if payload.difficulty else None
        )
        problem = await self._pick_problem(user, payload.problem_id, difficulty_enum)
        persona = WorkspacePersona(payload.persona)
        difficulty_resolved = difficulty_enum or ProblemDifficulty(problem.difficulty.value)
        now = utc_now()

        system_prompt = _SYSTEM_BASE + f" Tone: {_PERSONA_TONE[persona]}"
        user_prompt = (
            f"Open a mock interview for the problem: '{problem.title}' "
            f"(pattern: {problem.pattern_category}, difficulty: {difficulty_resolved.value}). "
            "Greet the candidate and ask an opening question about their initial approach. "
            'Respond ONLY with JSON key "question".'
        )
        parsed = await ai_json.provider_call(system_prompt, user_prompt)
        opening = (
            str(parsed.get("question", "")).strip()
            if parsed and parsed.get("question")
            else (
                f"Welcome to your {difficulty_resolved.value} mock interview on "
                f"'{problem.title}' ({problem.pattern_category}). "
                "Please describe your initial intuition: what category of problem is this, "
                "and what would your first data structure choice be?"
            )
        )
        source = ai_json.select_provider() if parsed else "fallback"

        transcript = [{"role": "interviewer", "text": opening, "at": now.isoformat()}]
        session = MockInterviewSession(
            user_id=user.id,
            problem_id=problem.id,
            persona=persona,
            difficulty=difficulty_resolved,
            status=MockInterviewStatus.IN_PROGRESS,
            transcript_json=transcript,
            readiness_delta=0.0,
            started_at=now,
        )
        await self.repo.add_session(session)
        await self.db.commit()
        session = await self.repo.get_session(user.id, session.id)
        return _detail(session)

    async def turn(
        self,
        user: User,
        session_id: int,
        payload: InterviewTurnRequest,
    ) -> InterviewTurnResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Interview session not found.")
        if session.status != MockInterviewStatus.IN_PROGRESS:
            raise HTTPException(status_code=400, detail="This interview session is no longer active.")

        transcript: list[dict[str, Any]] = list(session.transcript_json or [])
        now = utc_now()
        transcript.append({"role": "student", "text": payload.response.strip(), "at": now.isoformat()})

        turn_index = sum(1 for m in transcript if isinstance(m, dict) and m.get("role") == "student")
        probe_theme = _PROBE_THEMES[(turn_index - 1) % len(_PROBE_THEMES)]
        problem = session.problem
        ds_hint = session.transcript_json[0].get("text", "")[:60] if session.transcript_json else ""

        system_prompt = _SYSTEM_BASE + f" Tone: {_PERSONA_TONE[session.persona]}"
        user_prompt = (
            f"Problem: '{problem.title}' (pattern: {problem.pattern_category}). "
            f"Turn {turn_index}. Focus area for this follow-up: {probe_theme}. "
            f"Most recent student response: {payload.response.strip()[:300]}. "
            'Ask ONE focused follow-up question. Respond ONLY with JSON key "question".'
        )
        parsed = await ai_json.provider_call(system_prompt, user_prompt)
        if parsed and parsed.get("question"):
            follow_up = str(parsed["question"]).strip()
            source = ai_json.select_provider()
        else:
            fallback_template = _FALLBACK_QUESTIONS[(turn_index - 1) % len(_FALLBACK_QUESTIONS)]
            follow_up = fallback_template.replace("{data_structure}", problem.pattern_category)
            source = "fallback"

        transcript.append({"role": "interviewer", "text": follow_up, "at": utc_now().isoformat()})
        session.transcript_json = transcript
        await self.db.commit()

        return InterviewTurnResponse(
            transcript=_transcript_messages(transcript),
            source=source,  # type: ignore[arg-type]
        )

    async def finish(self, user: User, session_id: int) -> InterviewDetailResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Interview session not found.")
        if session.status == MockInterviewStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="This session is already evaluated.")
        if session.status == MockInterviewStatus.ABANDONED:
            raise HTTPException(status_code=400, detail="This session was abandoned.")

        transcript: list[dict[str, Any]] = list(session.transcript_json or [])
        student_turns = [m for m in transcript if isinstance(m, dict) and m.get("role") == "student"]
        if not student_turns:
            raise HTTPException(status_code=400, detail="No student responses to evaluate yet.")

        problem = session.problem
        combined_responses = " | ".join(str(m.get("text", "")) for m in student_turns[:6])
        system_prompt = (
            _SYSTEM_BASE
            + " Score the following interview transcript on six dimensions (0-100 each). "
            'Respond ONLY with JSON keys: "communication", "logic", "algorithm_selection", '
            '"data_structures", "optimization", "confidence" (integers 0-100), '
            '"strengths" (list of up to 3 strings), "improvements" (list of up to 3 strings), '
            '"feedback_summary" (1-2 sentences).'
        )
        user_prompt = (
            f"Problem: '{problem.title}' (pattern: {problem.pattern_category}, "
            f"difficulty: {session.difficulty.value}). "
            f"Student responses ({len(student_turns)} turns): {combined_responses[:600]}."
        )
        parsed = await ai_json.provider_call(system_prompt, user_prompt)

        if parsed and all(k in parsed for k in ("communication", "logic", "algorithm_selection",
                                                  "data_structures", "optimization", "confidence")):
            try:
                scores: dict[str, Any] = {
                    "communication": _clamp(float(parsed["communication"])),
                    "logic": _clamp(float(parsed["logic"])),
                    "algorithm_selection": _clamp(float(parsed["algorithm_selection"])),
                    "data_structures": _clamp(float(parsed["data_structures"])),
                    "optimization": _clamp(float(parsed["optimization"])),
                    "confidence": _clamp(float(parsed["confidence"])),
                    "strengths": list(parsed.get("strengths", []))[:3],
                    "improvements": list(parsed.get("improvements", []))[:3],
                    "source": ai_json.select_provider(),
                }
                scores["overall"] = _clamp(
                    sum(scores[k] for k in ("communication", "logic", "algorithm_selection",
                                            "data_structures", "optimization", "confidence")) / 6
                )
                feedback_summary = str(parsed.get("feedback_summary", "")).strip() or None
            except (TypeError, ValueError):
                scores = _fallback_heuristic_scores(transcript)
                feedback_summary = None
        else:
            scores = _fallback_heuristic_scores(transcript)
            feedback_summary = None

        if not feedback_summary:
            overall = scores["overall"]
            feedback_summary = (
                f"Overall Interview Readiness: {overall:.1f}/100. "
                + (
                    "Solid foundation — keep deepening the complexity and edge-case reasoning."
                    if overall >= 65
                    else "Build confidence by practicing pattern identification aloud before every solution."
                )
            )

        memory = await self.dash_repo.get_learning_memory(user.id)
        prior_readiness = float(getattr(memory, "interview_readiness", 0.0) if memory else 0.0)
        new_readiness = _clamp(0.6 * prior_readiness + 0.4 * float(scores["overall"]))
        delta = round(new_readiness - prior_readiness, 1)

        if memory:
            memory.interview_readiness = new_readiness

        session.scores_json = scores
        session.feedback_summary = feedback_summary
        session.status = MockInterviewStatus.COMPLETED
        session.completed_at = utc_now()
        session.readiness_delta = delta
        await self.db.commit()
        await self.db.refresh(session)
        return _detail(session)

    async def list_sessions(self, user: User) -> InterviewListResponse:
        sessions = await self.repo.list_sessions(user.id)
        return InterviewListResponse(
            items=[_session_summary(s) for s in sessions],
            has_data=bool(sessions),
        )

    async def get_detail(self, user: User, session_id: int) -> InterviewDetailResponse:
        session = await self.repo.get_session(user.id, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Interview session not found.")
        return _detail(session)
