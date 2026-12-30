"""Shared AI helpers for journal summaries and replay insights with fallbacks."""

from __future__ import annotations

import json
import logging

import httpx

from app.core.config import settings
from app.services import gemini_client

logger = logging.getLogger("logiclens.reflection_ai")

_SYSTEM_PROMPT = (
    "You are LogicLens, a reflective learning coach. Never include code. "
    "Respond ONLY with valid JSON using exactly the requested string keys."
)

_PATTERN_PITFALLS: dict[str, tuple[str, str]] = {
    "Arrays": (
        "Index boundaries are assumed rather than verified before access.",
        "Re-derive the loop invariant with a two-element example before coding.",
    ),
    "Strings": (
        "Off-by-one slicing and ignoring empty or single-character inputs.",
        "Trace the string build step by step with the shortest failing input.",
    ),
    "Linked Lists": (
        "Losing the head reference or missing the null-termination case.",
        "Draw the pointer states before and after each reassignment.",
    ),
    "Stacks": (
        "Forgetting to check emptiness before popping.",
        "State what the stack invariant is at each iteration.",
    ),
    "Queues": (
        "Mixing up enqueue/dequeue ends under pressure.",
        "Write the order of operations aloud before implementing.",
    ),
    "Trees": (
        "Skipping the null-child base case in recursion.",
        "Name the traversal order and why it fits the goal.",
    ),
    "Graphs": (
        "Not marking nodes visited, causing infinite cycles.",
        "Define visited-state transitions before choosing BFS or DFS.",
    ),
    "Recursion": (
        "Missing or wrong base case leading to runaway calls.",
        "State the smallest input and its direct answer first.",
    ),
    "Sliding Window": (
        "Shrinking the window with the wrong condition.",
        "Write the window invariant and when each edge moves.",
    ),
    "Dynamic Programming": (
        "Unclear state definition makes transitions unverifiable.",
        "Define the state in one sentence before any table is drawn.",
    ),
    "Greedy": (
        "Assuming local optimal choices compose a global optimum.",
        "Find one counterexample input before trusting the greedy rule.",
    ),
    "BFS/DFS": (
        "Choosing the wrong traversal for shortest-path guarantees.",
        "Ask which structure the layer order gives you.",
    ),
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


async def _call_gemini(user_prompt: str) -> str:
    return await gemini_client.call_gemini(
        _SYSTEM_PROMPT,
        user_prompt,
        max_output_tokens=260,
    )


async def _call_openai(user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.5,
        "max_tokens": 260,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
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


async def _provider_call(user_prompt: str) -> dict | None:
    provider = _select_provider()
    if provider == "none":
        return None
    try:
        raw = await (_call_gemini(user_prompt) if provider == "gemini" else _call_openai(user_prompt))
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Falling back from %s reflection AI call due to error: %s", provider, exc)
        return None
    parsed = _parse_json(raw)
    return parsed if parsed is not None else None


def _first_sentence(text: str, *, limit: int = 160) -> str:
    cleaned = " ".join(text.strip().split())
    for separator in (". ", "! ", "? "):
        index = cleaned.find(separator)
        if 0 < index < limit:
            return cleaned[: index + 1].strip()
    return cleaned[: limit - 1].rstrip() + "…"


def _pattern_defaults(pattern: str) -> tuple[str, str]:
    return _PATTERN_PITFALLS.get(pattern, ("The core invariant was never stated explicitly.", "Restate the approach in one sentence before reviewing."))


async def summarize_journal_reflection(
    *,
    what_clicked: str,
    mistakes_made: str | None,
    pattern: str,
) -> dict[str, str]:
    """Return {key_insight, common_pitfall, review_tip, source} for a reflection."""
    user_prompt = (
        "Summarize this solved-problem reflection into structured notes. Respond ONLY with JSON "
        'keys "key_insight", "common_pitfall", "review_tip" (one concise sentence each). '
        f"Pattern: {pattern}. What clicked: {what_clicked.strip()}. "
        f"Mistakes made: {(mistakes_made or 'None recorded').strip()}."
    )
    parsed = await _provider_call(user_prompt)
    if parsed is not None:
        key_insight = str(parsed.get("key_insight", "")).strip()
        common_pitfall = str(parsed.get("common_pitfall", "")).strip()
        review_tip = str(parsed.get("review_tip", "")).strip()
        if key_insight and common_pitfall and review_tip:
            return {
                "key_insight": key_insight,
                "common_pitfall": common_pitfall,
                "review_tip": review_tip,
                "source": _select_provider(),
            }

    pitfall_default, tip_default = _pattern_defaults(pattern)
    return {
        "key_insight": _first_sentence(what_clicked),
        "common_pitfall": _first_sentence(mistakes_made) if mistakes_made and mistakes_made.strip() else pitfall_default,
        "review_tip": tip_default,
        "source": "fallback",
    }


async def build_replay_insight(
    *,
    journey_titles: list[str],
    pattern: str,
    hints_used: int,
) -> dict[str, str]:
    """Return {message, focus_pattern, source} describing the reasoning journey."""
    user_prompt = (
        "Summarize this student's reasoning journey in one coaching sentence. Respond ONLY with "
        'JSON keys "message" and "focus_pattern". '
        f"Journey steps: {' -> '.join(journey_titles) or 'single-step session'}. "
        f"Pattern: {pattern}. Hints used: {hints_used}."
    )
    parsed = await _provider_call(user_prompt)
    if parsed is not None:
        message = str(parsed.get("message", "")).strip()
        focus = str(parsed.get("focus_pattern", "")).strip() or pattern
        if message:
            return {"message": message, "focus_pattern": focus, "source": _select_provider()}

    course_correction = next(
        (title for title in journey_titles if "Course-corrected" in title),
        None,
    )
    if course_correction:
        message = (
            f"The pivotal moment was {course_correction.lower()}; noticing the mismatch early kept "
            f"your {pattern} approach on track."
        )
    elif hints_used > 0:
        message = (
            f"Your {pattern} journey shows steady staged reasoning, though {hints_used} hint(s) "
            "were needed — try restating the invariant before asking next time."
        )
    else:
        message = (
            f"A clean {pattern} journey from pattern choice to solution with no hint dependency — "
            "keep protecting that reasoning-first habit."
        )
    return {"message": message, "focus_pattern": pattern, "source": "fallback"}
