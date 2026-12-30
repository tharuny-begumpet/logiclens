"""Code execution service with Judge0, Piston, and deterministic sandbox modes."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
import time

import httpx

from app.core.config import settings
from app.models.enums import ProgrammingLanguage
from app.schemas.workspace import (
    ExecutionCaseResult,
    ExecutionResultResponse,
)

logger = logging.getLogger("logiclens.execution")

_JUDGE0_LANGUAGE_IDS: dict[ProgrammingLanguage, int] = {
    ProgrammingLanguage.PYTHON: 71,
    ProgrammingLanguage.JAVA: 62,
    ProgrammingLanguage.C: 50,
    ProgrammingLanguage.CPP: 54,
    ProgrammingLanguage.JAVASCRIPT: 63,
}

_PISTON_RUNTIMES: dict[ProgrammingLanguage, tuple[str, str]] = {
    ProgrammingLanguage.PYTHON: ("python", "3.10.0"),
    ProgrammingLanguage.JAVA: ("java", "15.0.2"),
    ProgrammingLanguage.C: ("c", "10.2.0"),
    ProgrammingLanguage.CPP: ("c++", "10.2.0"),
    ProgrammingLanguage.JAVASCRIPT: ("javascript", "18.15.0"),
}


def _select_execution_provider() -> str:
    """Judge0 -> Piston (explicit) -> sandbox; auto stays offline-safe by default."""
    configured = settings.EXEC_PROVIDER.strip().lower()
    if configured == "sandbox":
        return "sandbox"
    if configured == "judge0":
        return "judge0" if settings.JUDGE0_URL.strip() else "sandbox"
    if configured == "piston":
        return "piston" if settings.PISTON_URL.strip() else "sandbox"
    # auto: only use real execution when an explicit Judge0 endpoint is configured.
    if settings.JUDGE0_URL.strip():
        return "judge0"
    return "sandbox"


def _normalize_tests(raw_tests: object, limit: int | None = None) -> list[dict[str, str]]:
    tests: list[dict[str, str]] = []
    if not isinstance(raw_tests, list):
        return tests
    for item in raw_tests:
        if not isinstance(item, dict):
            continue
        case = {
            "input": str(item.get("input", "")),
            "expected_output": str(item.get("expected_output", "") or ""),
        }
        tests.append(case)
        if limit is not None and len(tests) >= limit:
            break
    return tests


def _normalize_output(text: str | None) -> str:
    if not text:
        return ""
    lines = [line.rstrip() for line in str(text).splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _outputs_match(expected: str | None, actual: str | None) -> bool:
    if expected is None or expected == "":
        return True
    return _normalize_output(expected) == _normalize_output(actual)


def _isolated_subprocess_env() -> dict[str, str]:
    """Return a minimal environment without leaking backend secrets (.env)."""
    if os.name == "nt":
        return {
            key: os.environ[key]
            for key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")
            if key in os.environ
        }
    return {}


def _run_python_subprocess_sync(
    *,
    code: str,
    stdin_text: str,
    timeout_seconds: float,
) -> tuple[str, str, str]:
    """Run Python code in an isolated child process with stdin and hard timeout.

    Returns (status, stdout, stderr) where status is
    'ok' | 'runtime_error' | 'compile_error' | 'timeout'.
    """
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-c", code],
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            env=_isolated_subprocess_env(),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return "timeout", "", f"Execution timed out after {timeout_seconds:.1f}s."
    except OSError as exc:
        return "runtime_error", "", f"Sandbox failed to start: {exc}"

    stdout = (completed.stdout or "").rstrip("\n")
    stderr = (completed.stderr or "").rstrip("\n")
    if completed.returncode != 0:
        if "SyntaxError:" in stderr or "IndentationError:" in stderr:
            return "compile_error", stdout, stderr
        return "runtime_error", stdout, stderr
    return "ok", stdout, stderr


async def _run_judge0(
    *,
    language: ProgrammingLanguage,
    code: str,
    tests: list[dict[str, str]],
) -> ExecutionResultResponse | None:
    base_url = settings.JUDGE0_URL.strip().rstrip("/")
    headers = {"Content-Type": "application/json"}
    if settings.JUDGE0_API_KEY.strip():
        headers["X-RapidAPI-Key"] = settings.JUDGE0_API_KEY.strip()

    cases: list[ExecutionCaseResult] = []
    passed_count = 0
    status = "accepted"
    stdout_parts: list[str] = []
    total_time = 0.0
    total_memory = 0.0

    async with httpx.AsyncClient(timeout=settings.EXEC_REQUEST_TIMEOUT_SECONDS) as client:
        for index, case in enumerate(tests):
            payload = {
                "source_code": code,
                "language_id": _JUDGE0_LANGUAGE_IDS[language],
                "stdin": case["input"],
            }
            response = await client.post(f"{base_url}/submissions", json=payload, headers=headers, params={"wait": "true"})
            response.raise_for_status()
            data = response.json()
            status_id = int(data.get("status", {}).get("id", 0))
            actual = str(data.get("stdout") or "")
            stdout_parts.append(actual)
            case_passed = status_id == 3 and _outputs_match(case["expected_output"], actual)
            if status_id == 5:
                status = "timeout"
            elif status_id == 6:
                status = "compile_error"
            elif status_id not in (1, 2, 3):
                status = status if status in ("timeout", "compile_error") else "runtime_error"
            elif not case_passed and status == "accepted":
                status = "wrong_answer"
            passed_count += 1 if case_passed else 0
            cases.append(
                ExecutionCaseResult(
                    index=index,
                    input=case["input"],
                    expected_output=case["expected_output"] or None,
                    actual_output=actual or None,
                    passed=case_passed,
                )
            )
            total_time += float(data.get("time") or 0.0) * 1000.0
            total_memory += float(data.get("memory") or 0.0)

    return ExecutionResultResponse(
        provider="judge0",
        status=status,  # type: ignore[arg-type]
        stdout="\n".join(stdout_parts),
        stderr="",
        passed=passed_count,
        total=len(tests),
        time_ms=round(total_time, 1),
        memory_kb=round(total_memory, 1),
        cases=cases,
    )


async def _run_piston(
    *,
    language: ProgrammingLanguage,
    code: str,
    tests: list[dict[str, str]],
) -> ExecutionResultResponse | None:
    runtime, version = _PISTON_RUNTIMES[language]
    base_url = settings.PISTON_URL.strip().rstrip("/")

    cases: list[ExecutionCaseResult] = []
    passed_count = 0
    status = "accepted"
    stdout_parts: list[str] = []

    async with httpx.AsyncClient(timeout=settings.EXEC_REQUEST_TIMEOUT_SECONDS) as client:
        for index, case in enumerate(tests):
            payload = {
                "language": runtime,
                "version": version,
                "files": [{"content": code}],
                "stdin": case["input"],
            }
            response = await client.post(f"{base_url}/execute", json=payload)
            response.raise_for_status()
            data = response.json().get("run", {})
            actual = str(data.get("stdout") or "")
            stdout_parts.append(actual)
            exit_code = int(data.get("code") or 0)
            case_passed = exit_code == 0 and _outputs_match(case["expected_output"], actual)
            if exit_code != 0:
                status = "runtime_error"
            elif not case_passed and status == "accepted":
                status = "wrong_answer"
            passed_count += 1 if case_passed else 0
            cases.append(
                ExecutionCaseResult(
                    index=index,
                    input=case["input"],
                    expected_output=case["expected_output"] or None,
                    actual_output=actual or None,
                    passed=case_passed,
                )
            )

    return ExecutionResultResponse(
        provider="piston",
        status=status,  # type: ignore[arg-type]
        stdout="\n".join(stdout_parts),
        stderr="",
        passed=passed_count,
        total=len(tests),
        cases=cases,
    )


async def _run_sandbox(
    *,
    language: ProgrammingLanguage,
    code: str,
    tests: list[dict[str, str]],
) -> ExecutionResultResponse:
    """Run Python code in an isolated child process with stdin and hard timeout.

    Never blocks the FastAPI asyncio event loop on input(), sleep(), or loops.
    """
    if language != ProgrammingLanguage.PYTHON:
        return ExecutionResultResponse(
            provider="sandbox",
            status="runtime_error",
            stdout="",
            stderr=(
                f"Local sandbox supports Python only; configure Judge0 or Piston "
                f"for {language.value}."
            ),
            passed=0,
            total=len(tests),
            cases=[],
        )

    timeout_seconds = min(float(settings.EXEC_REQUEST_TIMEOUT_SECONDS), 5.0)
    started = time.perf_counter()
    cases: list[ExecutionCaseResult] = []
    passed_count = 0
    all_stdout: list[str] = []
    all_stderr: list[str] = []
    overall_status = "accepted"

    effective_tests = tests if tests else [{"input": "", "expected_output": ""}]
    for index, case in enumerate(effective_tests):
        stdin_text = case.get("input", "")
        run_status, actual, err_out = await asyncio.to_thread(
            _run_python_subprocess_sync,
            code=code,
            stdin_text=stdin_text,
            timeout_seconds=timeout_seconds,
        )
        all_stdout.append(actual)
        if err_out:
            all_stderr.append(err_out)

        expected = case.get("expected_output", "")
        case_passed = run_status == "ok" and _outputs_match(expected, actual)

        if run_status == "timeout":
            overall_status = "timeout"
        elif run_status == "compile_error" and overall_status != "timeout":
            overall_status = "compile_error"
        elif run_status == "runtime_error" and overall_status not in ("timeout", "compile_error"):
            overall_status = "runtime_error"
        elif not case_passed and overall_status == "accepted":
            overall_status = "wrong_answer"

        if tests:
            passed_count += 1 if case_passed else 0
            cases.append(
                ExecutionCaseResult(
                    index=index,
                    input=stdin_text,
                    expected_output=expected or None,
                    actual_output=actual or None,
                    passed=case_passed,
                )
            )

    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 1)
    return ExecutionResultResponse(
        provider="sandbox",
        status=overall_status,  # type: ignore[arg-type]
        stdout="\n".join(all_stdout),
        stderr="\n".join(all_stderr),
        passed=passed_count,
        total=len(cases),
        time_ms=elapsed_ms,
        memory_kb=0.0,
        cases=cases,
    )


async def run_execution(
    *,
    language: ProgrammingLanguage,
    code: str,
    raw_tests: object,
    full_suite: bool,
) -> ExecutionResultResponse:
    """Execute code against tests via the selected provider with sandbox fallback."""
    tests = _normalize_tests(raw_tests, limit=None if full_suite else 2)
    provider = _select_execution_provider()
    try:
        if provider == "judge0":
            result = await _run_judge0(language=language, code=code, tests=tests)
            if result is not None:
                return result
        elif provider == "piston":
            result = await _run_piston(language=language, code=code, tests=tests)
            if result is not None:
                return result
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("Falling back to sandbox execution due to error: %s", exc)
    return await _run_sandbox(language=language, code=code, tests=tests)
