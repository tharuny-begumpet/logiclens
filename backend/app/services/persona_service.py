"""Persona-aware AI helpers for coach chat, explain scoring, and code review."""

from __future__ import annotations

import json
import logging

import httpx

from app.core.config import settings
from app.core.constants import BEGINNER_SIMPLE_TOPICS, WORKSPACE_EXPLAIN_PASS_THRESHOLD
from app.models.enums import WorkspacePersona
from app.schemas.workspace import (
    CodeReviewResponse,
    ExecutionResultResponse,
    ReviewSection,
)
from app.services import gemini_client

logger = logging.getLogger("logiclens.persona")

_NO_CODE_GUARDRAIL = (
    "NEVER reveal full solution code, full pseudocode implementations, or completed functions. "
    "Guide with questions, invariant hints, and high-level structure only."
)

_PERSONA_PROMPTS: dict[WorkspacePersona, str] = {
    WorkspacePersona.TEACHER: (
        "You are a warm programming teacher who builds understanding step by step. " + _NO_CODE_GUARDRAIL
    ),
    WorkspacePersona.INTERVIEWER: (
        "You are a calm technical interviewer probing assumptions, invariants, and complexity "
        "trade-offs." + " " + _NO_CODE_GUARDRAIL
    ),
    WorkspacePersona.SOCRATIC: (
        "You are a Socratic mentor who answers almost exclusively with guiding questions. "
        + _NO_CODE_GUARDRAIL
    ),
    WorkspacePersona.GAME_MASTER: (
        "You are a playful game master who frames each problem as a quest stage with challenge "
        "flavor." + " " + _NO_CODE_GUARDRAIL
    ),
}

_PERSONA_OPENERS: dict[WorkspacePersona, str] = {
    WorkspacePersona.TEACHER: "Let's build the idea together.",
    WorkspacePersona.INTERVIEWER: "Let's calibrate your reasoning like an interview panel would.",
    WorkspacePersona.SOCRATIC: "Let's question our way to the pattern.",
    WorkspacePersona.GAME_MASTER: "Quest log updated.",
}


def _select_provider() -> str:
    configured = settings.AI_PROVIDER.strip().lower()
    if configured == "none":
        return "none"
    if configured == "gemini":
        return "gemini" if settings.GEMINI_API_KEY.strip() else "none"
    if configured == "openai":
        return "openai" if settings.OPENAI_API_KEY.strip() else "none"
    if settings.GEMINI_API_KEY.strip():
        return "gemini"
    if settings.OPENAI_API_KEY.strip():
        return "openai"
    return "none"


def _strip_code_fences(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


async def _call_gemini(system_prompt: str, user_prompt: str) -> str:
    return await gemini_client.call_gemini(
        system_prompt,
        user_prompt,
        max_output_tokens=320,
    )


async def _call_openai(system_prompt: str, user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.6,
        "max_tokens": 320,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.OPENAI_API_KEY.strip()}",
    }
    async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
    return str(data["choices"][0]["message"]["content"])


def _parse_json(raw_text: str) -> dict | None:
    try:
        parsed = json.loads(_strip_code_fences(raw_text))
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, float(value))), 1)


async def _provider_call(system_prompt: str, user_prompt: str) -> str | None:
    provider = _select_provider()
    if provider == "none":
        return None
    try:
        if provider == "gemini":
            return await _call_gemini(system_prompt, user_prompt)
        return await _call_openai(system_prompt, user_prompt)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Falling back from %s workspace AI call due to error: %s", provider, exc)
        return None


async def get_socratic_feedback(
    *,
    persona: WorkspacePersona,
    stage: int,
    pattern_choice: str | None,
    data_structure_choice: str | None,
) -> tuple[str, str, str]:
    """Return (message, question, source) for a stage submission."""
    stage_labels = {1: "Pattern Recognition", 2: "Algorithm Builder", 3: "Coding"}
    stage_label = stage_labels.get(stage, "Workspace")
    system_prompt = _PERSONA_PROMPTS[persona] + (
        ' Respond ONLY with JSON keys "message" and "question".'
    )
    user_prompt = (
        f"Stage completed: {stage_label}. "
        f"Chosen pattern: {pattern_choice or 'unknown'}. "
        f"Chosen data structure: {data_structure_choice or 'unknown'}. "
        "Congratulate briefly and pose the next Socratic question. Produce the JSON."
    )
    raw = await _provider_call(system_prompt, user_prompt)
    if raw is not None:
        parsed = _parse_json(raw)
        if parsed is not None:
            message = str(parsed.get("message", "")).strip()
            question = str(parsed.get("question", "")).strip()
            if message and question:
                return message, question, _select_provider()

    opener = _PERSONA_OPENERS[persona]
    focus = pattern_choice or "the core pattern"
    structure = data_structure_choice or "your chosen data structure"
    message = f"{opener} Your {stage_label} choices are locked in: {focus} with {structure}."
    question = (
        f"What property of the input makes {focus} the right lens for this problem, "
        "and what would break if you swapped the data structure?"
    )
    return message, question, "fallback"


def _fallback_explain_scores(
    *,
    explanation_text: str,
    pattern_choice: str | None,
    data_structure_choice: str | None,
    topic: str | None = None,
) -> dict[str, float]:
    """Semantic (bucket-coverage) scoring instead of exact keyword matching.

    Buckets: identity (pattern/structure naming), action (what the program does),
    reasoning (connectors/objective echoes), edge language (only rewarded for
    non-simple topics). Simple beginner topics never require traversal or
    edge-case phrasing to pass.
    """
    text = explanation_text.lower()
    length = len(explanation_text.strip())

    identity_terms: list[str] = []
    for choice in (pattern_choice, data_structure_choice):
        if choice:
            identity_terms.extend(part for part in choice.lower().split() if len(part) > 2)
    identity_terms.extend(["hash", "map", "dict", "list", "array", "string", "set", "stack", "queue", "two-pointer", "window", "recursion"])
    identity_hits = sum(1 for term in dict.fromkeys(identity_terms) if term in text)

    io_terms = ("input", "output", "result", "sum", "total", "integer", "number", "value")
    io_hits = sum(1 for term in io_terms if term in text)

    action_terms = (
        "read print return add sum count compare loop iterate iteration traversal scan traverse store "
        "update compute calculate divide multiply append pop open parse check call recursive split join "
        "reverse swap build search sort once pass frequency".split()
    )
    action_hits = sum(1 for term in action_terms if term in text)

    reasoning_terms = (
        "because so then if otherwise ensure first next finally until while therefore means that "
        "where whenever".split()
    )
    reasoning_hits = sum(1 for term in reasoning_terms if term in text)

    objective_hits = 0
    if topic:
        objective_hits = sum(
            1 for word in topic.lower().replace("/", " ").split() if len(word) > 3 and word in text
        )

    simple_topic = (topic or "") in BEGINNER_SIMPLE_TOPICS

    logic_quality = 45.0 + min(35.0, identity_hits * 12.0) + min(20.0, reasoning_hits * 7.0) + min(24.0, io_hits * 8.0)
    completeness = 48.0 + min(35.0, action_hits * 9.0) + min(15.0, objective_hits * 8.0)

    edge_words = ("edge", "empty", "corner", "boundary", "single element", "negative", "overflow", "zero")
    edge_hits = sum(1 for word in edge_words if word in text)
    if simple_topic:
        missing_edge_cases = _clamp(100.0 - completeness)
    else:
        missing_edge_cases = 15.0 + min(60.0, edge_hits * 20.0)

    confidence = 50.0
    if length >= 160:
        confidence += 20.0
    elif length >= 90:
        confidence += 12.0
    confidence += min(20.0, reasoning_hits * 6.0)

    return {
        "logic_quality": _clamp(logic_quality),
        "completeness": _clamp(completeness),
        "missing_edge_cases": _clamp(missing_edge_cases),
        "confidence": _clamp(confidence),
    }


async def score_explanation(
    *,
    persona: WorkspacePersona,
    explanation_text: str,
    pattern_choice: str | None,
    data_structure_choice: str | None,
    topic: str | None = None,
) -> dict[str, object]:
    """Score the pre-code explanation and decide the Stage 2 gate."""
    system_prompt = _PERSONA_PROMPTS[persona] + (
        " Score the student's pre-code explanation. Respond ONLY with JSON keys: "
        '"logic_quality", "completeness", "missing_edge_cases", "confidence" '
        "(integers 0-100), and \"feedback\" (one short coaching sentence)."
    )
    user_prompt = (
        f"Chosen pattern: {pattern_choice or 'unknown'}. "
        f"Chosen data structure: {data_structure_choice or 'unknown'}. "
        f"Student explanation: {explanation_text.strip()}. "
        "Produce the scoring JSON."
    )
    fallback_scores = _fallback_explain_scores(
        explanation_text=explanation_text,
        pattern_choice=pattern_choice,
        data_structure_choice=data_structure_choice,
        topic=topic,
    )
    scores = dict(fallback_scores)
    source = "fallback"

    raw = await _provider_call(system_prompt, user_prompt)
    if raw is not None:
        parsed = _parse_json(raw)
        if parsed is not None:
            try:
                scores = {
                    "logic_quality": _clamp(float(parsed["logic_quality"])),
                    "completeness": _clamp(float(parsed["completeness"])),
                    "missing_edge_cases": _clamp(float(parsed["missing_edge_cases"])),
                    "confidence": _clamp(float(parsed["confidence"])),
                }
                source = _select_provider()
            except (KeyError, TypeError, ValueError):
                scores = dict(fallback_scores)

    feedback = str(parsed.get("feedback", "")).strip() if raw is not None and parsed else ""
    average = sum(scores.values()) / len(scores)
    passed = average >= WORKSPACE_EXPLAIN_PASS_THRESHOLD
    if not feedback:
        if passed:
            feedback = (
                "Strong reasoning before code — the pattern, structure, and edge awareness are "
                "clear enough to unlock the Algorithm Builder."
            )
        else:
            feedback = (
                "Your reasoning needs more structure: name the pattern explicitly, describe how "
                "you traverse the input, and mention at least one edge case before coding."
            )

    return {
        "logic_quality": scores["logic_quality"],
        "completeness": scores["completeness"],
        "missing_edge_cases": scores["missing_edge_cases"],
        "confidence": scores["confidence"],
        "passed": passed,
        "feedback": feedback,
        "source": source,
    }


def _fallback_review(
    *,
    execution: ExecutionResultResponse,
    code: str,
    time_complexity: str | None,
) -> CodeReviewResponse:
    accepted = execution.status == "accepted" and execution.total > 0
    logic_score = 88.0 if accepted else 55.0
    optimization_score = 80.0 if accepted else 60.0
    edge_score = 90.0 if accepted else (45.0 if execution.status == "wrong_answer" else 65.0)
    practices_score = 75.0 if len(code.strip()) > 40 else 50.0

    logic_comment = (
        "The overall reasoning aligns with the chosen pattern and the staged plan."
        if accepted
        else "The control flow does not yet match the algorithm steps you designed; trace one failing case by hand."
    )
    optimization_comment = (
        f"Your declared time complexity ({time_complexity or 'not stated'}) appears consistent with the approach."
        if accepted
        else "Consider whether a redundant scan or recomputation inflates the runtime; aim for single-pass structure where possible."
    )
    edge_comment = (
        "Boundary conditions are covered by the passing suite."
        if accepted
        else "At least one test exposes an unhandled boundary — revisit empty, single-element, and extreme inputs."
    )
    practices_comment = (
        "Naming and decomposition read cleanly; keep the explanation-comment style."
        if practices_score >= 70.0
        else "Add meaningful names and split long blocks so the logic stays reviewable."
    )

    summary = (
        "Accepted solution with solid structure — reflect on which invariant made it correct."
        if accepted
        else "Not accepted yet: fix the failing behavior first, then re-run the suite."
    )

    return CodeReviewResponse(
        logic=ReviewSection(score=_clamp(logic_score), comment=logic_comment),
        optimization=ReviewSection(score=_clamp(optimization_score), comment=optimization_comment),
        edge_cases=ReviewSection(score=_clamp(edge_score), comment=edge_comment),
        best_practices=ReviewSection(score=_clamp(practices_score), comment=practices_comment),
        summary=summary,
        source="fallback",
    )


async def review_code(
    *,
    persona: WorkspacePersona,
    language: str,
    code: str,
    execution: ExecutionResultResponse,
    time_complexity: str | None,
) -> CodeReviewResponse:
    """Produce the structured AI code review (logic/optimization/edge cases/best practices)."""
    system_prompt = _PERSONA_PROMPTS[persona] + (
        " Review the submitted code. Respond ONLY with JSON keys "
        '"logic", "optimization", "edge_cases", "best_practices" '
        '(each an object of "score" 0-100 and "comment"), plus "summary".'
    )
    case_lines = "; ".join(
        f"case {case.index + 1}: {'pass' if case.passed else 'fail'}" for case in execution.cases
    )
    user_prompt = (
        f"Language: {language}. Declared time complexity: {time_complexity or 'not stated'}. "
        f"Execution status: {execution.status}. Passed {execution.passed}/{execution.total}. "
        f"Cases: {case_lines or 'no cases'}. "
        f"Code:\n{code}\nProduce the review JSON."
    )

    raw = await _provider_call(system_prompt, user_prompt)
    if raw is not None:
        parsed = _parse_json(raw)
        if parsed is not None:
            try:
                sections = {}
                for key in ("logic", "optimization", "edge_cases", "best_practices"):
                    block = parsed[key]
                    sections[key] = ReviewSection(
                        score=_clamp(float(block["score"])),
                        comment=str(block["comment"]).strip(),
                    )
                summary = str(parsed["summary"]).strip()
                if summary and all(sections[key].comment for key in sections):
                    return CodeReviewResponse(
                        logic=sections["logic"],
                        optimization=sections["optimization"],
                        edge_cases=sections["edge_cases"],
                        best_practices=sections["best_practices"],
                        summary=summary,
                        source=_select_provider(),  # type: ignore[arg-type]
                    )
            except (KeyError, TypeError, ValueError):
                pass

    return _fallback_review(execution=execution, code=code, time_complexity=time_complexity)


_CORRECTION_FALLBACKS: dict[str, tuple[str, str, str]] = {
    "understand": (
        "One or more problem-understanding fields are missing or too thin.",
        "The workspace cannot confirm you have identified the input, output, constraints, and objective.",
        "Restate each of the four fields in one concrete sentence, mentioning the actual data types involved.",
    ),
    "explain": (
        "Your pre-code reasoning lacks structure.",
        "Without naming the pattern, traversal, and an edge case, the approach cannot be verified before coding.",
        "Name the chosen pattern explicitly, describe how you traverse the input, and mention at least one boundary case.",
    ),
    "pseudocode": (
        "The algorithm steps or pseudocode do not yet form a complete plan.",
        "A plan that skips a loop variable update or a return path cannot be translated into correct code.",
        "Rewrite the steps as an ordered list where each step consumes the previous step's output and ends with the final return.",
    ),
    "code": (
        "The submitted code does not pass the full test suite.",
        "At least one case exposes a mismatch between the plan and the implementation.",
        "Trace the smallest failing input by hand against your pseudocode, then fix the first divergent line.",
    ),
}

_HINT_BANK: dict[tuple[int, int], str] = {
    (1, 1): "Re-read the problem statement and name the input's data type out loud.",
    (1, 2): "Write what the program must print for one concrete example before coding.",
    (1, 3): "List the boundary inputs (empty, single element, extremes) — they usually reveal the constraints.",
    (1, 4): "Your understanding misses how the pieces connect — map input → transformation → output.",
    (1, 5): "Rewrite the objective as one sentence starting with “Given …, return …”.",
    (1, 6): "With your objective restated, pick the smallest input and predict the exact output.",
    (2, 1): "Decide whether one pass over the input is enough to produce the answer.",
    (2, 2): "Think about which single data structure (list, dict, set) makes the lookup trivial.",
    (2, 3): "State the invariant that stays true after every iteration of your main loop.",
    (2, 4): "Your approach skips the state that must carry between steps — name it explicitly.",
    (2, 5): "Attach the update rule to your chosen structure and the loop boundary that owns it.",
    (2, 6): "Your approach now needs only the return step — state it, then move to pseudocode.",
    (3, 1): "Turn your approach into numbered plain-language steps first.",
    (3, 2): "Each pseudocode line should either read input, update state, or decide — nothing else.",
    (3, 3): "Walk your pseudocode through the smallest example and mark where the result appears.",
    (3, 4): "A step consumes state the previous one never produced — align the ordering.",
    (3, 5): "Add the missing decision/update line so every branch ends at the return step.",
    (3, 6): "Pseudocode is complete — translate it one line at a time in the coding stage.",
    (4, 1): "Start from your pseudocode and translate one line at a time.",
    (4, 2): "Check your loop bounds: does it need to include the last element?",
    (4, 3): "Print intermediate values for a tiny input and compare against your expected output.",
    (4, 4): "The failing line diverges from its pseudocode counterpart — fix that line only.",
    (4, 5): "Apply the one-word fix (guard, reindex, rename, update) at the flagged line.",
    (4, 6): "Re-run the suite; if green, submit — otherwise revisit level 3 with the new trace.",
}


async def correction_feedback(stage_key: str, context: str) -> dict[str, str | None]:
    """Return {what_wrong, why_wrong, how_to_correct} for a failing gate."""
    system_prompt = _PERSONA_PROMPTS[WorkspacePersona.TEACHER] + (
        " A student submitted an incorrect attempt. Respond ONLY with JSON keys "
        '"what_wrong", "why_wrong", "how_to_correct" — each one concise sentence, '
        "and never the full solution."
    )
    user_prompt = f"Failing stage: {stage_key}. Attempt context: {context[:400]}."
    parsed = await _provider_call(system_prompt, user_prompt)
    if parsed is not None:
        what_wrong = str(parsed.get("what_wrong", "")).strip() or None
        why_wrong = str(parsed.get("why_wrong", "")).strip() or None
        how_to_correct = str(parsed.get("how_to_correct", "")).strip() or None
        if what_wrong and how_to_correct:
            return {
                "what_wrong": what_wrong,
                "why_wrong": why_wrong,
                "how_to_correct": how_to_correct,
            }
    what, why, how = _CORRECTION_FALLBACKS.get(
        stage_key, _CORRECTION_FALLBACKS["code"]
    )
    return {"what_wrong": what, "why_wrong": why, "how_to_correct": how}


async def evaluate_understanding(
    *,
    input_desc: str,
    output_desc: str,
    constraints_desc: str,
    objective_desc: str,
    problem_description: str,
) -> tuple[bool | None, str | None]:
    """AI evaluation of the Understand stage; returns (None, None) when keyless."""
    system_prompt = _PERSONA_PROMPTS[WorkspacePersona.TEACHER] + (
        " Evaluate whether the student correctly understands the problem. Respond ONLY with "
        'JSON keys "passed" (boolean) and "message" (one short sentence).'
    )
    user_prompt = (
        f"Problem: {problem_description[:300]}. Student understanding — Input: {input_desc[:200]}. "
        f"Output: {output_desc[:200]}. Constraints: {constraints_desc[:200]}. "
        f"Objective: {objective_desc[:200]}."
    )
    parsed = await _provider_call(system_prompt, user_prompt)
    if parsed is None:
        return None, None
    try:
        return bool(parsed["passed"]), str(parsed.get("message", "")).strip() or None
    except (KeyError, TypeError, ValueError):
        return None, None


async def progressive_hint(stage: int, level: int, context: str) -> tuple[str, str]:
    """Return (clue, source) for a progressive workspace hint; never reveals code."""
    system_prompt = _PERSONA_PROMPTS[WorkspacePersona.SOCRATIC] + (
        ' Respond ONLY with JSON key "clue" — one sentence, no code.'
    )
    user_prompt = (
        f"Stage {stage} of 4 (Understand/Approach/Pseudocode/Code), hint level {level} of 6. "
        f"Context: {context[:300]}."
    )
    parsed = await _provider_call(system_prompt, user_prompt)
    if parsed is not None:
        clue = str(parsed.get("clue", "")).strip()
        if clue:
            return clue, _select_provider()
    base = _HINT_BANK.get((stage, level), _HINT_BANK[(stage, min(level, 6))])
    guidance = _category_guidance(context)
    return (f"{base} {guidance}" if guidance else base), "fallback"


def _category_guidance(context: str) -> str | None:
    from app.core.constants import CATEGORY_HINT_GUIDANCE

    lowered = context.lower()
    for category, guidance in CATEGORY_HINT_GUIDANCE.items():
        if category.split()[0].lower() in lowered:
            return guidance
    return None


def learning_feedback_lists(
    *,
    execution,
    review,
    pattern: str,
    topic: str,
    difficulty: str,
) -> dict[str, object]:
    """Deterministically compose learning-oriented post-submission feedback."""
    accepted = execution.status == "accepted" and execution.total > 0
    sections = {
        "Logic": review.logic,
        "Optimization": review.optimization,
        "Edge Cases": review.edge_cases,
        "Best Practices": review.best_practices,
    }

    strengths: list[str] = []
    mistakes: list[str] = []
    suggestions: list[str] = []

    for label, section in sections.items():
        if section.score >= 65.0:
            strengths.append(f"{label} — {section.comment}")
        else:
            mistakes.append(f"{label} — {section.comment}")

    if accepted:
        strengths.insert(0, f"Execution — all {execution.total} test case(s) passed.")
    else:
        failed = [c for c in execution.cases if not c.passed]
        mistakes.insert(
            0,
            f"Execution — {len(failed)} of {execution.total} test case(s) failed; "
            "trace the smallest failing input first.",
        )

    if review.optimization.score < 75.0:
        suggestions.append(review.optimization.comment)
    if review.edge_cases.score < 75.0:
        suggestions.append(review.edge_cases.comment)
    if not suggestions:
        suggestions.append(
            "Consider stating the invariant and complexity aloud before your next submission to lock the habit in."
        )

    concepts: list[str] = [pattern]
    if review.edge_cases.score < 70.0:
        concepts.append("edge-case handling")
    if review.optimization.score < 70.0:
        concepts.append("complexity analysis")
    if review.logic.score < 70.0:
        concepts.append("loop invariants")
    if pattern == "Recursion":
        concepts.append("recursion base cases")

    from app.core.constants import BEGINNER_TOPICS

    if topic in BEGINNER_TOPICS:
        rating = "Beginner"
    else:
        rating = {
            "beginner": "Beginner",
            "easy": "Easy",
            "medium": "Medium",
            "hard": "Hard",
        }.get(difficulty, "Easy")

    return {
        "strengths": strengths[:4],
        "mistakes": mistakes[:4],
        "suggestions": suggestions[:3],
        "concepts_to_revise": concepts[:4],
        "difficulty_rating": rating,
    }


async def coach_reply(
    *,
    persona: WorkspacePersona,
    message: str,
    stage: int,
    pattern_choice: str | None,
    hints_used: int,
) -> tuple[str, str]:
    """Return (reply, source) for one Socratic coach turn (never code)."""
    system_prompt = _PERSONA_PROMPTS[persona] + (
        ' Respond ONLY with JSON key "reply" containing one short coaching paragraph.'
    )
    user_prompt = (
        f"Current stage: {stage}. Chosen pattern: {pattern_choice or 'unknown'}. "
        f"Hints used so far: {hints_used}. Student message: {message.strip()}. "
        "Reply with a Socratic nudge (no code). Produce the JSON."
    )
    raw = await _provider_call(system_prompt, user_prompt)
    if raw is not None:
        parsed = _parse_json(raw)
        if parsed is not None:
            reply = str(parsed.get("reply", "")).strip()
            if reply:
                return reply, _select_provider()

    stage_focus = {1: "the pattern and data structure fit", 2: "your step ordering and complexity", 3: "translating the plan into code"}
    reply = (
        f"{_PERSONA_OPENERS[persona]} Before I hint further — restate in one sentence why "
        f"{stage_focus.get(stage, 'your current plan')} holds for this input. "
        "Which smallest example would prove or disprove it?"
    )
    return reply, "fallback"
