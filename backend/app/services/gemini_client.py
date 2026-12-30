"""Resilient Gemini client with model discovery, fallback chain, and lifecycle logging.

All Gemini traffic across LogicLens routes through `call_gemini`, which:

1. discovers currently available text-capable Flash models from the List Models
   API (cached), filtering out non-text variants (TTS, image, embeddings, live),
2. tries the configured model first — unless it is a non-text variant, which is
   skipped with a warning — then discovered/static Flash fallbacks on 404/400
   "model not found" responses,
3. retries once with backoff on 429/503 before aborting the chain so callers
   immediately use deterministic fallbacks,
4. logs the requested model, the failure reason, whether another model or a
   retry was attempted, and the final outcome at every step.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger("logiclens.gemini")

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# Ordered Flash-family fallbacks used when discovery is unavailable. Keep the
# newest GA aliases first; append new Flash models here as Google ships them.
STATIC_FLASH_FALLBACKS: tuple[str, ...] = (
    "gemini-flash-latest",
    "gemini-2.5-flash",
    "gemini-2.0-flash-001",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
)

# Model-id tokens that mark non-text capabilities unsuitable for LogicLens
# prompts (audio/TTS, image generation, embeddings, realtime/live sessions).
_NON_TEXT_MODEL_TOKENS: tuple[str, ...] = (
    "tts",
    "image",
    "imagen",
    "embedding",
    "embed",
    "live",
    "veo",
    "aqa",
    "audio",
)

_RETRYABLE_STATUS_CODES: tuple[int, ...] = (429, 503)
_RETRY_BACKOFF_SECONDS: float = 1.5
_RETRY_ATTEMPTS: int = 2

_DISCOVERY_CACHE_TTL_SECONDS: float = 600.0
_discovery_cache: tuple[float, list[str]] | None = None


def reset_discovery_cache() -> None:
    """Clear the cached model list (useful in tests)."""
    global _discovery_cache
    _discovery_cache = None


def is_non_text_model(model_id: str) -> bool:
    """Return True for audio/image/embedding/live model variants."""
    lowered = model_id.lower()
    return any(token in lowered for token in _NON_TEXT_MODEL_TOKENS)


def is_text_flash_model(model_id: str) -> bool:
    """Return True for Flash-family ids suitable for text prompts."""
    return "flash" in model_id.lower() and not is_non_text_model(model_id)


async def discover_flash_models() -> list[str]:
    """Return currently available text-capable Flash model ids (cached 10 min).

    Stable ids are ordered before preview/experimental ids. Never raises:
    network/auth failures log a warning and yield an empty list so callers can
    rely on the static fallback chain instead.
    """
    global _discovery_cache
    now = time.monotonic()
    if _discovery_cache is not None and (now - _discovery_cache[0]) < _DISCOVERY_CACHE_TTL_SECONDS:
        return list(_discovery_cache[1])

    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key:
        logger.info("Gemini model discovery skipped: no API key configured.")
        _discovery_cache = (now, [])
        return []

    stable: list[str] = []
    previews: list[str] = []
    try:
        async with httpx.AsyncClient(timeout=min(settings.AI_REQUEST_TIMEOUT_SECONDS, 10.0)) as client:
            response = await client.get(
                f"{_BASE_URL}/models",
                headers={"x-goog-api-key": api_key},
            )
            response.raise_for_status()
            payload: dict[str, Any] = response.json()
        for entry in payload.get("models", []):
            if not isinstance(entry, dict):
                continue
            model_id = str(entry.get("name", "")).rsplit("/", 1)[-1]
            if not is_text_flash_model(model_id):
                continue
            methods = entry.get("supportedGenerationMethods", [])
            if methods and "generateContent" not in methods:
                continue
            if "preview" in model_id.lower() or "experimental" in model_id.lower():
                previews.append(model_id)
            else:
                stable.append(model_id)
        flash_models = stable + previews
        logger.info(
            "Gemini model discovery found %d text Flash model(s) (stable=%d): %s",
            len(flash_models),
            len(stable),
            flash_models,
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        logger.warning(
            "Gemini model discovery failed (reason=%s); will use static Flash fallback chain.",
            exc,
        )
        flash_models = []

    _discovery_cache = (now, flash_models)
    return list(flash_models)


def candidate_models(discovered: list[str]) -> list[str]:
    """Build the ordered retry chain: configured model first, then fallbacks.

    A configured model that is a non-text variant (e.g. a TTS preview) is
    skipped with a warning so text prompts never route to audio/image models.
    """
    configured = settings.GEMINI_MODEL.strip() or STATIC_FLASH_FALLBACKS[1]
    ordered: list[str] = []
    if configured and not is_non_text_model(configured):
        ordered.append(configured)
    else:
        logger.warning(
            "Configured GEMINI_MODEL '%s' is not a text-generation model; skipping it and using "
            "text Flash fallbacks instead.",
            configured,
        )
    for model in (*discovered, *STATIC_FLASH_FALLBACKS):
        if model and model not in ordered and not is_non_text_model(model):
            ordered.append(model)
    return ordered or list(STATIC_FLASH_FALLBACKS)


async def _generate(model: str, payload: dict[str, Any], headers: dict[str, str]) -> str:
    """Execute one generateContent call and return the response text."""
    async with httpx.AsyncClient(timeout=settings.AI_REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{_BASE_URL}/models/{model}:generateContent",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
    return str(data["candidates"][0]["content"]["parts"][0]["text"])


async def call_gemini(
    system_prompt: str,
    user_prompt: str,
    *,
    max_output_tokens: int = 320,
    temperature: float = 0.6,
) -> str:
    """Call Gemini with automatic Flash-model fallback; raise on total failure.

    Raises the last httpx error so existing service-level except blocks keep
    routing to deterministic fallbacks unchanged.
    """
    api_key = settings.GEMINI_API_KEY.strip()
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        },
    }

    candidates = candidate_models(await discover_flash_models())
    configured = settings.GEMINI_MODEL.strip() or candidates[0]
    last_exc: Exception | None = None

    for model in candidates:
        for attempt in range(1, _RETRY_ATTEMPTS + 1):
            try:
                text = await _generate(model, payload, headers)
                if model != configured:
                    logger.info(
                        "Gemini succeeded with fallback model '%s' (configured model '%s' was "
                        "unavailable).",
                        model,
                        configured,
                    )
                return text
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                status_code = exc.response.status_code
                reason = f"HTTP {status_code}"
                if status_code in (400, 404):
                    logger.warning(
                        "Gemini model '%s' unavailable (reason=%s); trying next candidate model.",
                        model,
                        reason,
                    )
                    break  # next candidate model
                if status_code in _RETRYABLE_STATUS_CODES and attempt < _RETRY_ATTEMPTS:
                    logger.warning(
                        "Gemini rate-limited/server-busy for model '%s' (reason=%s); retrying once "
                        "after %.1fs backoff.",
                        model,
                        reason,
                        _RETRY_BACKOFF_SECONDS,
                    )
                    await asyncio.sleep(_RETRY_BACKOFF_SECONDS)
                    continue
                logger.warning(
                    "Gemini call failed for model '%s' (reason=%s); aborting model retry chain — "
                    "caller will use deterministic fallback.",
                    model,
                    reason,
                )
                raise
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
                last_exc = exc
                logger.warning(
                    "Gemini call failed for model '%s' (reason=%s); aborting model retry chain — "
                    "caller will use deterministic fallback.",
                    model,
                    exc,
                )
                raise

    logger.error(
        "All Gemini candidate models failed (attempted=%s); raising last error so the caller "
        "uses its deterministic fallback.",
        candidates,
    )
    assert last_exc is not None
    raise last_exc
