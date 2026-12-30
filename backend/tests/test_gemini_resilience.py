"""Unit tests for the resilient Gemini client and service delegation seams."""

from __future__ import annotations

import httpx
import pytest

from app.core.config import settings
from app.services import ai_insight_service, ai_json, gemini_client, persona_service
from app.services import reflection_ai_service


def _status_error(status_code: int, url: str) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", url)
    response = httpx.Response(status_code, request=request)
    return httpx.HTTPStatusError(f"HTTP {status_code}", request=request, response=response)


@pytest.fixture(autouse=True)
def _reset_discovery_cache() -> None:
    gemini_client.reset_discovery_cache()


async def test_discovery_skipped_without_api_key() -> None:
    monkeypatch_key = ""
    original = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = monkeypatch_key
    try:
        assert await gemini_client.discover_flash_models() == []
    finally:
        settings.GEMINI_API_KEY = original


def test_candidate_models_ordering_and_dedup() -> None:
    original = settings.GEMINI_MODEL
    settings.GEMINI_MODEL = "gemini-deprecated-flash"
    try:
        candidates = gemini_client.candidate_models(["gemini-2.5-flash", "gemini-flash-latest"])
    finally:
        settings.GEMINI_MODEL = original
    assert candidates[0] == "gemini-deprecated-flash"
    assert len(candidates) == len(set(candidates))
    assert "gemini-flash-latest" in candidates
    assert "gemini-2.5-flash" in candidates


async def test_configured_model_404_falls_through_to_next_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-deprecated-flash")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    async def _fake_discover() -> list[str]:
        return ["gemini-2.5-flash", "gemini-flash-latest"]

    attempted: list[str] = []

    async def _fake_generate(model: str, _payload, _headers) -> str:
        attempted.append(model)
        if model == "gemini-deprecated-flash":
            raise _status_error(404, f"https://example.invalid/{model}:generateContent")
        return '{"clue": "recovered via fallback model"}'

    monkeypatch.setattr(gemini_client, "discover_flash_models", _fake_discover)
    monkeypatch.setattr(gemini_client, "_generate", _fake_generate)

    text = await gemini_client.call_gemini("system", "user")
    assert text == '{"clue": "recovered via fallback model"}'
    assert attempted[0] == "gemini-deprecated-flash"
    assert attempted[1] in {"gemini-2.5-flash", "gemini-flash-latest"}
    assert len(attempted) == 2


async def test_all_models_404_raises_for_deterministic_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-deprecated-flash")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    async def _fake_discover() -> list[str]:
        return []

    attempted: list[str] = []

    async def _fake_generate(model: str, _payload, _headers) -> str:
        attempted.append(model)
        raise _status_error(404, f"https://example.invalid/{model}:generateContent")

    monkeypatch.setattr(gemini_client, "discover_flash_models", _fake_discover)
    monkeypatch.setattr(gemini_client, "_generate", _fake_generate)

    with pytest.raises(httpx.HTTPStatusError):
        await gemini_client.call_gemini("system", "user")
    assert len(attempted) == len(gemini_client.candidate_models([]))


async def test_quota_error_retries_once_then_aborts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(gemini_client, "_RETRY_BACKOFF_SECONDS", 0.0)

    async def _fake_discover() -> list[str]:
        return ["gemini-flash-latest"]

    attempted: list[str] = []

    async def _fake_generate(model: str, _payload, _headers) -> str:
        attempted.append(model)
        raise _status_error(429, f"https://example.invalid/{model}:generateContent")

    monkeypatch.setattr(gemini_client, "discover_flash_models", _fake_discover)
    monkeypatch.setattr(gemini_client, "_generate", _fake_generate)

    with pytest.raises(httpx.HTTPStatusError):
        await gemini_client.call_gemini("system", "user")
    assert attempted == [settings.GEMINI_MODEL, settings.GEMINI_MODEL]


async def test_quota_error_recovers_on_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(gemini_client, "_RETRY_BACKOFF_SECONDS", 0.0)

    async def _fake_discover() -> list[str]:
        return []

    calls: list[int] = []

    async def _fake_generate(_model: str, _payload, _headers) -> str:
        calls.append(1)
        if len(calls) == 1:
            raise _status_error(429, "https://example.invalid/gemini-2.5-flash:generateContent")
        return '{"clue": "recovered after backoff"}'

    monkeypatch.setattr(gemini_client, "discover_flash_models", _fake_discover)
    monkeypatch.setattr(gemini_client, "_generate", _fake_generate)

    text = await gemini_client.call_gemini("system", "user")
    assert text == '{"clue": "recovered after backoff"}'
    assert len(calls) == 2


def test_non_text_models_are_filtered_from_candidates() -> None:
    assert gemini_client.is_non_text_model("gemini-2.5-flash-preview-tts")
    assert gemini_client.is_non_text_model("gemini-2.5-flash-image")
    assert gemini_client.is_non_text_model("text-embedding-004")
    assert not gemini_client.is_non_text_model("gemini-2.5-flash")
    assert not gemini_client.is_non_text_model("gemini-flash-latest")

    original = settings.GEMINI_MODEL
    settings.GEMINI_MODEL = "gemini-2.5-flash-preview-tts"
    try:
        candidates = gemini_client.candidate_models(
            ["gemini-2.5-flash-preview-tts", "gemini-2.5-flash", "gemini-2.0-flash-preview-tts"]
        )
    finally:
        settings.GEMINI_MODEL = original

    assert candidates[0] in {"gemini-2.5-flash", "gemini-flash-latest"}
    assert all(not gemini_client.is_non_text_model(model) for model in candidates)
    assert "gemini-2.5-flash-preview-tts" not in candidates


async def test_service_delegation_seams_use_shared_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _fake_call(system_prompt: str, user_prompt: str, **_kwargs) -> str:
        return f"gemini-ok::{user_prompt}"

    monkeypatch.setattr(gemini_client, "call_gemini", _fake_call)

    assert await ai_insight_service._call_gemini("insight-prompt") == "gemini-ok::insight-prompt"
    assert await reflection_ai_service._call_gemini("reflect-prompt") == "gemini-ok::reflect-prompt"
    assert await persona_service._call_gemini("sys", "persona-prompt") == "gemini-ok::persona-prompt"
    assert await ai_json._call_gemini("sys", "shared-prompt") == "gemini-ok::shared-prompt"
