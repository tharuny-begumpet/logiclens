"""AI Recommendation Engine using Gemini/OpenAI with a deterministic fallback."""

from __future__ import annotations

import json
import logging

import httpx

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import ROADMAP_STAGE_PATTERNS
from app.core.security import utc_now
from app.models.learning_memory import LearningMemory
from app.models.logic_dna import LogicDNA
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.problem_repository import ProblemRepository
from app.schemas.problems import (
    RecommendedProblemCard,
    RecommendationResponse,
)
from app.services.roadmap_service import RoadmapService, canonical_pattern, pattern_mastery_map

logger = logging.getLogger("logiclens.recommendations")

_SYSTEM_PROMPT = (
    "You are LogicLens, a 'Think Before You Code' recommendation engine. "
    "NEVER include code snippets or pseudocode. "
    "Respond ONLY with valid JSON containing exactly these string keys: "
    '"next_problem" (one of the candidate problem titles, or empty string), '
    '"next_topic" (one roadmap topic), '
    '"next_pattern" (one algorithmic pattern name), '
    '"recommended_difficulty" (exactly one of: easy, medium, hard), '
    '"mock_interview_prompt" (one short Socratic mock-interview opener question), '
    'and "reason" (one concise sentence explaining the choice).'
)

_VALID_DIFFICULTIES = {"easy", "medium", "hard"}

# In-memory cache keyed by (user_id, iso_date) so GET /recommendations stays read-only.
_RECOMMENDATION_CACHE: dict[tuple[int, str], RecommendationResponse] = {}


def clear_recommendation_cache() -> None:
    """Clear the in-memory recommendation cache (useful in tests)."""
    _RECOMMENDATION_CACHE.clear()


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


async def _call_gemini(user_prompt: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    payload = {
        "system_instruction": {"parts": [{"text": _SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 320},
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": settings.GEMINI_API_KEY.strip(),
    }
    async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
    return str(data["candidates"][0]["content"]["parts"][0]["text"])


async def _call_openai(user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.6,
        "max_tokens": 320,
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


def _parse_recommendation_json(raw_text: str) -> dict[str, str] | None:
    try:
        parsed = json.loads(_strip_code_fences(raw_text))
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    cleaned = {str(key): str(value).strip() for key, value in parsed.items()}
    if not cleaned.get("next_topic") or not cleaned.get("mock_interview_prompt"):
        return None
    if cleaned.get("recommended_difficulty") not in _VALID_DIFFICULTIES:
        cleaned["recommended_difficulty"] = "medium"
    return cleaned


def _compute_logic_score(dna: LogicDNA | None) -> float:
    if dna is None:
        return 0.0
    scores = [
        dna.pattern_recognition_score,
        dna.decomposition_score,
        dna.edge_case_score,
        dna.complexity_intuition_score,
        dna.debugging_score,
        dna.consistency_score,
    ]
    return round(max(0.0, min(100.0, sum(scores) / len(scores))), 1)


def _difficulty_ladder(logic_score: float) -> str:
    if logic_score < 40.0:
        return "easy"
    if logic_score < 75.0:
        return "medium"
    return "hard"


def _fallback_pattern(next_topic: str, weak_patterns: list[str]) -> str:
    for name in weak_patterns:
        canonical = canonical_pattern(name)
        if canonical:
            return canonical
    stage_patterns = ROADMAP_STAGE_PATTERNS.get(next_topic, ())
    return stage_patterns[0] if stage_patterns else "Arrays"


class RecommendationService:
    """Reads learning_memory and logic_dna to produce the next-best recommendation."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProblemRepository(db)
        self.dashboard_repo = DashboardRepository(db)
        self.roadmap_service = RoadmapService(db)

    def _weak_patterns(self, memory: LearningMemory | None) -> list[str]:
        names: list[str] = []
        raw = memory.weak_patterns if memory else None
        for item in raw or []:
            if isinstance(item, str) and item.strip():
                names.append(item.strip())
            elif isinstance(item, dict):
                name = str(item.get("pattern") or item.get("topic") or item.get("name") or "").strip()
                if name:
                    names.append(name)
        return list(dict.fromkeys(names))

    def _pick_default_card(
        self,
        candidates: list[RecommendedProblemCard],
        *,
        preferred_topic: str | None,
        difficulty: str,
    ) -> RecommendedProblemCard | None:
        if not candidates:
            return None
        topic_ranked = [
            card for card in candidates if preferred_topic and card.topic.lower() == preferred_topic.lower()
        ]
        pool = topic_ranked or candidates
        difficulty_match = [card for card in pool if card.difficulty == difficulty]
        chosen = (difficulty_match or pool)[0]
        return chosen

    async def get_recommendation(self, user: User) -> RecommendationResponse:
        cache_day = utc_now().date().isoformat()
        cache_key = (user.id, cache_day)
        cached = _RECOMMENDATION_CACHE.get(cache_key)
        if cached is not None:
            return cached

        memory = await self.dashboard_repo.get_learning_memory(user.id)
        dna = await self.dashboard_repo.get_logic_dna(user.id)
        logic_score = _compute_logic_score(dna)
        weak_patterns = self._weak_patterns(memory)
        mastery = pattern_mastery_map(dna)
        weak_or_focus = [
            pattern
            for pattern, score in mastery.items()
            if 0.0 < score < 35.0
        ] or weak_patterns

        roadmap = await self.roadmap_service.get_roadmap(user)
        unlocked_nodes = [node for node in roadmap.nodes if node.state != "locked"]
        current_topic = roadmap.current_topic or next(
            (node.topic for node in unlocked_nodes), "Basics"
        )

        candidate_cards: list[RecommendedProblemCard] = []
        seen_problem_ids: set[int] = set()
        for node in unlocked_nodes:
            for problem_item in node.problems:
                if problem_item.status == "solved" or problem_item.id in seen_problem_ids:
                    continue
                seen_problem_ids.add(problem_item.id)
                candidate_cards.append(
                    RecommendedProblemCard(
                        id=problem_item.id,
                        slug=problem_item.slug,
                        title=problem_item.title,
                        difficulty=problem_item.difficulty,
                        pattern_category=problem_item.pattern_category,
                        topic=problem_item.topic,
                    )
                )

        ladder_difficulty = _difficulty_ladder(logic_score)
        default_card = self._pick_default_card(
            candidate_cards,
            preferred_topic=current_topic,
            difficulty=ladder_difficulty,
        )
        fallback_topic = current_topic
        fallback_pattern = _fallback_pattern(fallback_topic, weak_or_focus or weak_patterns)
        fallback_reason = (
            f"Reinforce {fallback_pattern} with a {ladder_difficulty} {fallback_topic} problem "
            "before moving deeper into the roadmap."
        )
        fallback_prompt = (
            f"Mock interview opener: describe, without writing code, how you would recognize a "
            f"{fallback_pattern} problem and what invariant keeps your {fallback_topic} approach correct."
        )

        recommendation = self._build_fallback(
            next_problem=default_card,
            next_topic=fallback_topic,
            next_pattern=fallback_pattern,
            difficulty=ladder_difficulty,
            prompt=fallback_prompt,
            reason=fallback_reason,
        )

        provider = _select_provider()
        if provider != "none":
            candidate_summary = "; ".join(
                f"{card.title} (topic: {card.topic}, pattern: {card.pattern_category}, "
                f"difficulty: {card.difficulty})"
                for card in candidate_cards[:8]
            )
            user_prompt = (
                f"Student preferred language: {user.preferred_language.value}. "
                f"Logic Score: {round(logic_score, 1)}/100. "
                f"Unlocked roadmap topics: {', '.join(node.topic for node in unlocked_nodes) or 'Basics'}. "
                f"Weak/focus patterns: {', '.join(weak_or_focus or weak_patterns) or 'None recorded'}. "
                f"Candidate problems: {candidate_summary or 'None yet'}. "
                "Choose the single best next problem and produce the recommendation JSON."
            )
            try:
                raw = (
                    await _call_gemini(user_prompt)
                    if provider == "gemini"
                    else await _call_openai(user_prompt)
                )
                parsed = _parse_recommendation_json(raw)
                if parsed is not None:
                    ai_title = parsed.get("next_problem", "")
                    matched_card = next(
                        (
                            card
                            for card in candidate_cards
                            if card.title.strip().lower() == ai_title.strip().lower()
                        ),
                        None,
                    )
                    recommendation = RecommendationResponse(
                        next_problem=matched_card or default_card,
                        next_topic=parsed.get("next_topic") or fallback_topic,
                        next_pattern=parsed.get("next_pattern") or fallback_pattern,
                        recommended_difficulty=parsed.get(
                            "recommended_difficulty", ladder_difficulty
                        ),
                        mock_interview_prompt=parsed["mock_interview_prompt"],
                        reason=parsed.get("reason") or fallback_reason,
                        source=provider,  # type: ignore[arg-type]
                        generated_at=utc_now(),
                    )
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
                logger.warning("Falling back from %s recommendation due to error: %s", provider, exc)

        _RECOMMENDATION_CACHE[cache_key] = recommendation
        return recommendation

    def _build_fallback(
        self,
        *,
        next_problem: RecommendedProblemCard | None,
        next_topic: str,
        next_pattern: str,
        difficulty: str,
        prompt: str,
        reason: str,
    ) -> RecommendationResponse:
        return RecommendationResponse(
            next_problem=next_problem,
            next_topic=next_topic,
            next_pattern=next_pattern,
            recommended_difficulty=difficulty,  # type: ignore[arg-type]
            mock_interview_prompt=prompt,
            reason=reason,
            source="fallback",
            generated_at=utc_now(),
        )
