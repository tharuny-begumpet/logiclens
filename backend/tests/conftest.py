"""Shared pytest configuration: keep the suite fast and deterministic.

AI-touching endpoints exercise deterministic fallbacks by default here.
Tests that assert live-provider behavior (insight/persona/reflection/gemini
resilience suites) monkeypatch settings themselves after this fixture runs,
so their overrides always win.
"""

from __future__ import annotations

import pytest

from app.core.config import settings


@pytest.fixture(autouse=True)
def _disable_external_ai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "AI_PROVIDER", "none")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
