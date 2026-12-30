"""Daily AI Insight service using optional Gemini/OpenAI APIs with Socratic fallback."""

from __future__ import annotations

import json
import logging
from datetime import date

import httpx

from app.core.config import settings
from app.core.security import utc_now
from app.models.enums import AIPersona
from app.schemas.dashboard import DailyAIInsight
from app.services import gemini_client

logger = logging.getLogger("logiclens.ai_insight")

_SYSTEM_PROMPT = (
    "You are LogicLens, a 'Think Before You Code' Socratic coaching assistant. "
    "NEVER include code snippets, pseudocode blocks, or full solutions. "
    "Respond ONLY with valid JSON containing exactly three string keys: "
    '"message" (1-2 concise growth-oriented coaching sentences), '
    '"focus_pattern" (one algorithmic pattern name), and '
    '"socratic_question" (one short open-ended question to spark thinking before coding).'
)

_PERSONA_TONE: dict[AIPersona, str] = {
    AIPersona.SOCRATIC_GUIDE: "Use calm, curious Socratic questioning.",
    AIPersona.STRICT_INTERVIEWER: "Use crisp, interview-calibrated feedback focused on invariants and complexity.",
    AIPersona.ENCOURAGING_MENTOR: "Use warm, confidence-building coaching focused on steady progress.",
}

# In-memory cache keyed by (user_id, iso_date, persona_value) so GET /summary stays read-only.
_INSIGHT_CACHE: dict[tuple[int, str, str], DailyAIInsight] = {}


def clear_insight_cache() -> None:
    """Clear the in-memory daily insight cache (useful in tests)."""
    _INSIGHT_CACHE.clear()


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


def _parse_insight_json(raw_text: str, *, default_focus: str) -> tuple[str, str, str] | None:
    try:
        parsed = json.loads(_strip_code_fences(raw_text))
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    message = str(parsed.get("message", "")).strip()
    focus = str(parsed.get("focus_pattern", default_focus)).strip() or default_focus
    question = str(parsed.get("socratic_question", "")).strip()
    if not message or not question:
        return None
    return message, focus, question


def _build_fallback_insight(
    *,
    full_name: str,
    persona: AIPersona,
    strong_topics: list[str],
    weak_topics: list[str],
    current_streak: int,
    logic_score: float,
) -> DailyAIInsight:
    first_name = full_name.split(" ")[0] if full_name.strip() else "Builder"
    focus = weak_topics[0] if weak_topics else "Arrays"
    strong = strong_topics[0] if strong_topics else None

    if strong and weak_topics:
        base = (
            f"Nice momentum, {first_name} — your foundation in {strong} is paying off. "
            f"Today is a great opportunity to sharpen {focus} with deliberate pattern recognition."
        )
    elif weak_topics:
        base = (
            f"Every strong engineer builds intuition one pattern at a time, {first_name}. "
            f"Focus on {focus} today by explaining your approach aloud before thinking about syntax."
        )
    elif current_streak > 0:
        base = (
            f"You're on a {current_streak}-day streak, {first_name}! "
            f"With a Logic Score of {round(logic_score)}, challenge yourself to spot edge cases earlier on {focus}."
        )
    else:
        base = (
            f"Welcome to LogicLens, {first_name}. Start by mapping inputs, outputs, and invariants "
            f"on foundational {focus} problems — clarity before code always wins."
        )

    if persona == AIPersona.STRICT_INTERVIEWER:
        question = (
            f"Before choosing a data structure for {focus}, what invariant must remain true "
            "at every step to avoid redundant work?"
        )
    elif persona == AIPersona.ENCOURAGING_MENTOR:
        question = (
            f"When you look at a {focus} problem, what small example helps you see the repeating "
            "pattern right away?"
        )
    else:
        question = (
            f"What property of the input would tell you that {focus} is a stronger fit than a "
            "brute-force scan?"
        )

    return DailyAIInsight(
        message=base,
        focus_pattern=focus,
        socratic_question=question,
        source="fallback",
        persona=persona.value,
        generated_at=utc_now(),
    )


def _select_provider() -> str:
    configured = settings.AI_PROVIDER.strip().lower()
    if configured == "none":
        return "none"
    if configured == "gemini":
        return "gemini" if settings.GEMINI_API_KEY.strip() else "none"
    if configured == "openai":
        return "openai" if settings.OPENAI_API_KEY.strip() else "none"
    # auto
    if settings.GEMINI_API_KEY.strip():
        return "gemini"
    if settings.OPENAI_API_KEY.strip():
        return "openai"
    return "none"


async def _call_gemini(user_prompt: str) -> str:
    return await gemini_client.call_gemini(
        _SYSTEM_PROMPT,
        user_prompt,
        max_output_tokens=220,
    )


async def _call_openai(user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.6,
        "max_tokens": 220,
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


async def get_daily_ai_insight(
    *,
    user_id: int,
    full_name: str,
    persona: AIPersona,
    strong_topics: list[str],
    weak_topics: list[str],
    current_streak: int,
    logic_score: float,
    today: date | None = None,
) -> DailyAIInsight:
    """Return a cached daily Socratic coaching insight using Gemini/OpenAI or fallback."""
    cache_day = (today or utc_now().date()).isoformat()
    cache_key = (user_id, cache_day, persona.value)
    cached = _INSIGHT_CACHE.get(cache_key)
    if cached is not None:
        return cached

    provider = _select_provider()
    default_focus = weak_topics[0] if weak_topics else "Arrays"

    if provider != "none":
        user_prompt = (
            f"Tone: {_PERSONA_TONE[persona]} "
            f"Student first name: {full_name.split(' ')[0] if full_name.strip() else 'Learner'}. "
            f"Logic Score: {round(logic_score, 1)}/100. "
            f"Current Streak: {current_streak} days. "
            f"Strong topics: {', '.join(strong_topics) or 'None yet'}. "
            f"Focus/weak topics: {', '.join(weak_topics) or 'Arrays (just starting)'}. "
            "Produce today's short Socratic coaching insight as JSON."
        )
        try:
            raw = await (_call_gemini(user_prompt) if provider == "gemini" else _call_openai(user_prompt))
            parsed = _parse_insight_json(raw, default_focus=default_focus)
            if parsed is not None:
                message, focus_pattern, socratic_question = parsed
                insight = DailyAIInsight(
                    message=message,
                    focus_pattern=focus_pattern,
                    socratic_question=socratic_question,
                    source=provider,  # type: ignore[arg-type]
                    persona=persona.value,
                    generated_at=utc_now(),
                )
                _INSIGHT_CACHE[cache_key] = insight
                return insight
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            logger.warning("Falling back from %s daily insight due to error: %s", provider, exc)

    fallback = _build_fallback_insight(
        full_name=full_name,
        persona=persona,
        strong_topics=strong_topics,
        weak_topics=weak_topics,
        current_streak=current_streak,
        logic_score=logic_score,
    )
    _INSIGHT_CACHE[cache_key] = fallback
    return fallback
