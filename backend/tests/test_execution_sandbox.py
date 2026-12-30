"""Regression tests for isolated subprocess Python execution."""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.models.enums import ProgrammingLanguage
from app.services import execution_service


@pytest.fixture(autouse=True)
def _force_sandbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "EXEC_PROVIDER", "sandbox")
    monkeypatch.setattr(settings, "EXEC_REQUEST_TIMEOUT_SECONDS", 1.5)


async def test_input_without_cases_does_not_hang() -> None:
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.PYTHON,
        code="x = input()\nprint(x)",
        raw_tests=[],
        full_suite=False,
    )
    assert result.provider == "sandbox"
    assert result.status == "runtime_error"
    assert "EOFError" in result.stderr


async def test_stdin_and_output_matching() -> None:
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.PYTHON,
        code="a = int(input())\nb = int(input())\nprint(a + b)",
        raw_tests=[{"input": "3\n4\n", "expected_output": "7"}],
        full_suite=False,
    )
    assert result.status == "accepted"
    assert result.passed == 1
    assert result.total == 1
    assert result.stdout == "7"


async def test_infinite_loop_times_out_cleanly() -> None:
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.PYTHON,
        code="while True:\n    pass",
        raw_tests=[],
        full_suite=False,
    )
    assert result.status == "timeout"
    assert "timed out" in result.stderr.lower()


async def test_syntax_error_reports_compile_error() -> None:
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.PYTHON,
        code="def broken(:\n    pass",
        raw_tests=[],
        full_suite=False,
    )
    assert result.status == "compile_error"
    assert "SyntaxError" in result.stderr


async def test_env_secrets_are_not_leaked_to_subprocess(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "super-secret-value-12345")
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.PYTHON,
        code="import os\nprint(os.environ.get('JWT_SECRET_KEY', 'MISSING'))",
        raw_tests=[],
        full_suite=False,
    )
    assert result.status == "accepted"
    assert result.stdout == "MISSING"


async def test_non_python_language_rejected_in_local_sandbox() -> None:
    result = await execution_service.run_execution(
        language=ProgrammingLanguage.JAVA,
        code="class Main { public static void main(String[] a) {} }",
        raw_tests=[],
        full_suite=False,
    )
    assert result.status == "runtime_error"
    assert "Python only" in result.stderr
