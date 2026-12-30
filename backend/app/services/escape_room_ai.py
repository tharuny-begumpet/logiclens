"""Socratic AI helpers for Escape Room hints and guide chat."""

from __future__ import annotations

from app.services.ai_json import NO_CODE_GUARDRAIL, provider_call, select_provider

_SYSTEM_HINT = (
    "You are a LogicLens escape room hint system. "
    + NO_CODE_GUARDRAIL
    + " Respond ONLY with JSON key \"clue\" (one short sentence)."
)

_SYSTEM_GUIDE = (
    "You are a Socratic LogicLens escape room guide. "
    + NO_CODE_GUARDRAIL
    + " Respond ONLY with JSON key \"reply\" (one guiding question or nudge, no code)."
)

_HINT_FALLBACK: dict[tuple[int, int], str] = {
    (1, 1): "Think about which pattern category the problem's title or keywords hint at.",
    (1, 2): "Consider what trade-off between time and space the best data structure makes.",
    (1, 3): "The answer is a core pattern — which one handles frequency counting most naturally?",
    (2, 1): "Read each step and ask: does it produce something the next step can consume?",
    (2, 2): "Identify the invariant: what must be true before and after each step?",
    (2, 3): "Start from the final output and work backwards to find the first necessary action.",
    (3, 1): "Look at the return or loop boundary — is it one-off from what it should be?",
    (3, 2): "Trace the smallest non-trivial input through the code to see where the result diverges.",
    (3, 3): "The bug is in one operator or one expression — name the invariant it should maintain.",
    (4, 1): "Describe just the input: data type, size, constraints.",
    (4, 2): "State the worst-case input and count how many times the core loop runs.",
    (4, 3): "Every O(n) algorithm visits each element a constant number of times — does yours?",
    (5, 1): "Make the simplest solution work first; correctness before optimization.",
    (5, 2): "Trace your code on the smallest sample input before submitting.",
    (5, 3): "Check every edge case: empty input, one element, all identical elements.",
}

_GUIDE_FALLBACK: dict[int, str] = {
    1: "What property of the input tells you which pattern fits best — size, structure, or query type?",
    2: "If you name the state before and after each step, do they chain naturally?",
    3: "What does the function guarantee at its boundary — what invariant is broken?",
    4: "Can you articulate in one sentence what changes between input and output?",
    5: "What is the smallest input that would expose a bug in your current approach?",
}


async def generate_hint(room: int, level: int, context: str) -> tuple[str, str]:
    parsed = await provider_call(
        _SYSTEM_HINT,
        f"Room {room}, hint level {level}. Context: {context}. Give a level-{level} Socratic clue.",
    )
    if parsed and str(parsed.get("clue", "")).strip():
        return str(parsed["clue"]).strip(), select_provider()
    return _HINT_FALLBACK.get((room, level), _HINT_FALLBACK[(room, min(level, 3))]), "fallback"


async def socratic_guide(room: int, message: str, context: str) -> tuple[str, str]:
    parsed = await provider_call(
        _SYSTEM_GUIDE,
        f"Room {room}. Student message: {message.strip()[:300]}. Context: {context[:200]}.",
    )
    if parsed and str(parsed.get("reply", "")).strip():
        return str(parsed["reply"]).strip(), select_provider()
    return _GUIDE_FALLBACK.get(room, _GUIDE_FALLBACK[1]), "fallback"
