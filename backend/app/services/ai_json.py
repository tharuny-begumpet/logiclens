"""Shared AI provider plumbing for Module 7 services (interview + report)."""

from __future__ import annotations

import json
import logging

import httpx

from app.core.config import settings
from app.services import gemini_client

logger = logging.getLogger("logiclens.ai_json")

NO_CODE_GUARDRAIL = (
    "NEVER reveal full solution code, pseudocode implementations, or working algorithms. "
    "Guide with questions and reasoning prompts only."
)


def select_provider() -> str:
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


def strip_code_fences(raw: str) -> str:
    cleaned = raw.strip()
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
        max_output_tokens=400,
    )


async def _call_openai(system_prompt: str, user_prompt: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.6,
        "max_tokens": 400,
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


async def provider_call(system_prompt: str, user_prompt: str) -> dict | None:
    """Return parsed JSON dict or None on any error/no-provider."""
    provider = select_provider()
    if provider == "none":
        return None
    try:
        raw = (
            await _call_gemini(system_prompt, user_prompt)
            if provider == "gemini"
            else await _call_openai(system_prompt, user_prompt)
        )
        parsed = json.loads(strip_code_fences(raw))
        return parsed if isinstance(parsed, dict) else None
    except (httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("AI call failed (%s): %s", provider, exc)
        return None
