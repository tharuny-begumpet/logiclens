"""Coding Workspace debug service: analyze, progressive hints, explain, run, visualize."""

from __future__ import annotations

import ast
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CATEGORY_HINT_GUIDANCE
from app.models.enums import ProgrammingLanguage
from app.schemas.coding import (
    DebugAnalyzeRequest,
    DebugAnalyzeResponse,
    DebugExplainRequest,
    DebugExplainResponse,
    DebugHintRequest,
    DebugHintResponse,
    DebugRunRequest,
    DebugVisualizeRequest,
    DebugVisualizeResponse,
    StageCorrection,
    TraceErrorInfo,
    TraceStep,
)
from app.schemas.workspace import ExecutionResultResponse
from app.services import ai_json, execution_service, gemini_client, persona_service

_HINT_CLUES: dict[int, str] = {
    1: "Re-read the failing area and name what you expect it to do in one sentence.",
    2: "Identify the concept involved (types, indices, loop bounds, state updates) and where it applies here.",
    3: "Focus on the exact line the report flags; what value does it receive versus what it needs?",
    4: "That line breaks the rule the concept depends on — state the rule, then the violation.",
    5: "Describe the one-word fix (rename, reindex, guard, update) without rewriting the code yet.",
    6: "Here is the corrected code — compare it against your version line by line.",
}

_ERROR_GUIDANCE: dict[str, str] = {
    "TypeError": "Both operands must be compatible types (e.g., int with int, or str with str).",
    "IndexError": "Check the last valid index (len - 1) before accessing an element.",
    "KeyError": "Use .get(key, default) or check membership before dictionary access.",
    "NameError": "Define or import the name before it is used; check spelling and scope.",
    "AttributeError": "Confirm the object actually has that attribute for its type.",
    "ValueError": "Validate the value's shape/range before converting or using it.",
    "IndentationError": "Align indentation with the surrounding block exactly.",
    "SyntaxError": "Compare the statement against the language grammar for that line.",
    "ZeroDivisionError": "Guard the divisor with a zero check before dividing.",
    "ImportError": "Verify the module name and that the dependency is installed.",
}


def _clamp_list(values: list[str], limit: int = 5) -> list[str]:
    return [str(v) for v in values if str(v).strip()][:limit]


class CodingDebugService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ---------------- Analyze ----------------
    def _static_python_analysis(self, code: str) -> dict[str, Any]:
        syntax_errors: list[str] = []
        tree = None
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            syntax_errors.append(f"Line {exc.lineno or 1}: {exc.msg}")

        logical_errors: list[str] = []
        runtime_errors: list[str] = []
        practice_issues: list[str] = []
        edge_notes: list[str] = []

        loop_depth = 0
        max_loop_depth = 0
        has_recursion = False

        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
                    loop_depth += 1
                    max_loop_depth = max(max_loop_depth, loop_depth)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for inner in ast.walk(node):
                        if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
                            if inner.func.id == node.name:
                                has_recursion = True
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id == "eval":
                        runtime_errors.append("eval() executes arbitrary input — replace it with a literal or int().")
                if isinstance(node, ast.ExceptHandler):
                    if node.type is None:
                        practice_issues.append("A bare 'except:' swallows every error; catch the specific exception.")
            for node in ast.walk(tree):
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                    runtime_errors.append("Division found — guard the divisor against zero before dividing.")

        if loop_depth > 0:
            loop_depth = 0  # reset for a simpler nesting estimate below
        nesting = 0
        max_nesting = 0
        for line in code.splitlines():
            stripped = line.strip()
            if stripped.startswith(("for ", "while ")):
                nesting += 1
                max_nesting = max(max_nesting, nesting)
            elif stripped and not line.startswith((" ", "\t")):
                nesting = 0
        complexity = "O(1)" if max_nesting == 0 else (f"O(n^{max_nesting})" if max_nesting > 1 else "O(n)")

        if has_recursion:
            logical_errors.append("Recursive call detected — confirm a base case exists before the recursive branch.")
        if code.count("print(") > 3:
            practice_issues.append("Multiple debug prints present — remove them once behavior is verified.")
        for index, line in enumerate(code.splitlines(), start=1):
            if len(line) > 100:
                practice_issues.append(f"Line {index} exceeds 100 characters — split it for readability.")
        if "input(" in code:
            edge_notes.append("Handle empty or malformed input() values before conversion.")
        if "[" in code and "]" in code:
            edge_notes.append("Check index boundaries for the empty and single-element cases.")
        if "{" in code and "}" in code:
            edge_notes.append("Use .get() for dictionary keys that may be absent.")

        return {
            "syntax_errors": syntax_errors,
            "logical_errors": logical_errors,
            "runtime_errors": runtime_errors,
            "edge_case_notes": edge_notes,
            "practice_issues": practice_issues,
            "complexity": complexity,
        }

    async def analyze(self, payload: DebugAnalyzeRequest) -> DebugAnalyzeResponse:
        findings: dict[str, Any]
        if payload.language == "python":
            findings = self._static_python_analysis(payload.code)
        else:
            findings = {
                "syntax_errors": [],
                "logical_errors": ["Review loop bounds and state updates manually for this language."],
                "runtime_errors": [],
                "edge_case_notes": ["List the smallest inputs that could break the flow."],
                "practice_issues": [],
                "complexity": "O(n)",
            }

        wrong_output_notes: list[str] = []
        if payload.expected_output is not None and payload.sample_input is not None:
            execution = await execution_service.run_execution(
                language=ProgrammingLanguage(payload.language),
                code=payload.code,
                raw_tests=[
                    {"input": payload.sample_input, "expected_output": payload.expected_output}
                ],
                full_suite=False,
            )
            if execution.status == "accepted":
                wrong_output_notes.append("Sample case passes — compare hidden/edge cases next.")
            else:
                wrong_output_notes.append(
                    f"Sample case fails (status={execution.status}); expected "
                    f"{payload.expected_output!r} but execution returned {execution.stdout!r}."
                )

        parsed = await ai_json.provider_call(
            "You are LogicLens, a code-debugging mentor. Never rewrite the whole program. "
            'Respond ONLY with JSON keys "syntax_errors", "logical_errors", "runtime_errors", '
            '"wrong_output_notes", "edge_case_notes", "practice_issues" (string lists), '
            '"complexity" (string), "summary" (1-2 sentences).',
            (
                f"Language: {payload.language}. Statement: {(payload.problem_statement or '')[:300]}. "
                f"Expected output: {payload.expected_output or 'n/a'}. Code:\n{payload.code[:3000]}"
            ),
        )

        if parsed:
            for key in (
                "syntax_errors", "logical_errors", "runtime_errors",
                "wrong_output_notes", "edge_case_notes", "practice_issues",
            ):
                findings[key] = _clamp_list(
                    list(findings.get(key, [])) + [str(v) for v in parsed.get(key, [])]
                )
            complexity = str(parsed.get("complexity", "")).strip() or findings["complexity"]
            summary = str(parsed.get("summary", "")).strip()
            source = ai_json.select_provider()
        else:
            complexity = findings["complexity"]
            summary = (
                "Static analysis found "
                f"{len(findings['syntax_errors'])} syntax issue(s), "
                f"{len(findings['logical_errors'] + findings['runtime_errors'])} logic/runtime risk(s), and "
                f"{len(findings['practice_issues'])} practice note(s)."
            )
            source = "fallback"

        return DebugAnalyzeResponse(
            syntax_errors=findings["syntax_errors"],
            logical_errors=findings["logical_errors"],
            runtime_errors=findings["runtime_errors"],
            wrong_output_notes=wrong_output_notes,
            edge_case_notes=findings["edge_case_notes"],
            complexity=complexity,
            practice_issues=findings["practice_issues"],
            summary=summary or "Analysis complete.",
            source=source,  # type: ignore[arg-type]
        )

    # ---------------- Progressive hints ----------------
    def _category_guidance(self, text: str) -> str | None:
        lowered = text.lower()
        for category, guidance in CATEGORY_HINT_GUIDANCE.items():
            if category.split()[0].lower() in lowered:
                return guidance
        return None

    async def hint(self, payload: DebugHintRequest) -> DebugHintResponse:
        context = " ".join(
            part for part in (payload.problem_statement, payload.analysis_summary) if part
        )[:400]
        guidance = self._category_guidance(context or payload.code)
        clue = _HINT_CLUES[payload.level]
        if payload.level <= 5 and guidance:
            clue = f"{clue} Category cue: {guidance}"

        correction: StageCorrection | None = None
        code: str | None = None

        if payload.level == 6:
            if not payload.reveal_code:
                clue = (
                    "The corrected code is ready — press Reveal Corrected Code to fetch it. "
                    "Try hint level 5 once more if you want one more nudge instead."
                )
            else:
                fixed = await self._ai_fix(payload.code, payload.language, context)
                code = fixed
                clue = _HINT_CLUES[6]
                if fixed is None:
                    clue = (
                        "AI correction is unavailable right now; re-run Analyze, apply hint 5's "
                        "one-word fix, and try the reveal again."
                    )
        elif payload.level >= 4:
            correction_raw = await persona_service.correction_feedback(
                "code", context or payload.code[:400]
            )
            correction = StageCorrection(**correction_raw)

        return DebugHintResponse(
            level=payload.level,
            clue=clue,
            correction=correction,
            code=code,
            source="fallback",  # overridden below when AI enriched the clue
        )

    async def _ai_fix(self, code: str, language: str, context: str) -> str | None:
        system_prompt = (
            "You are LogicLens, a debugging mentor. Repair ONLY the defect(s) described; keep the "
            "learner's structure and names. Respond ONLY with JSON key \"fixed_code\" containing "
            "the full corrected program."
        )
        user_prompt = f"Language: {language}. Context: {context[:300]}. Code:\n{code[:8000]}"
        try:
            raw = await gemini_client.call_gemini(system_prompt, user_prompt, max_output_tokens=900)
        except Exception:
            return None
        parsed = ai_json.strip_code_fences(raw)
        try:
            import json

            payload = json.loads(parsed)
            fixed = str(payload.get("fixed_code", "")).strip()
            return fixed or None
        except (ValueError, TypeError):
            return None

    # ---------------- Explain ----------------
    async def explain(self, payload: DebugExplainRequest) -> DebugExplainResponse:
        parsed = await ai_json.provider_call(
            "You are LogicLens, a code-explainer mentor. Never include full solutions. "
            'Respond ONLY with JSON key "explanation" (2-4 sentences).',
            (
                f"Language: {payload.language}. Statement: {(payload.problem_statement or '')[:200]}. "
                f"Code:\n{payload.code[:3000]}"
            ),
        )
        if parsed and str(parsed.get("explanation", "")).strip():
            return DebugExplainResponse(
                explanation=str(parsed["explanation"]).strip(),
                source=ai_json.select_provider(),  # type: ignore[arg-type]
            )
        lines = payload.code.strip().splitlines()
        first = next((line.strip() for line in lines if line.strip()), "")
        return DebugExplainResponse(
            explanation=(
                f"This program runs {len(lines)} line(s) starting at “{first[:60]}”. Walk it against "
                "the smallest input, note each variable change, and mark where the result diverges "
                "from the expected output."
            ),
            source="fallback",
        )

    # ---------------- Run ----------------
    async def run(self, payload: DebugRunRequest) -> ExecutionResultResponse:
        tests: list[dict[str, str]] = []
        if payload.expected_output is not None or payload.sample_input is not None:
            tests.append(
                {
                    "input": payload.sample_input or "",
                    "expected_output": payload.expected_output or "",
                }
            )
        return await execution_service.run_execution(
            language=ProgrammingLanguage(payload.language),
            code=payload.code,
            raw_tests=tests,
            full_suite=False,
        )

    # ---------------- Visualize ----------------
    async def visualize(
        self,
        payload: DebugVisualizeRequest,
    ) -> DebugVisualizeResponse:
        code_lines = payload.code.strip().splitlines()
        steps: list[TraceStep] = [
            TraceStep(
                order=index,
                line=index,
                event="line",
                locals={},
                call_stack=[],
                loop_iteration=None,
                condition_result=None,
                output_delta=None,
            )
            for index in range(1, len(code_lines) + 1)
        ]
        error: TraceErrorInfo | None = None
        if payload.language == "python":
            try:
                ast.parse(payload.code)
            except SyntaxError as exc:
                error = TraceErrorInfo(
                    type="SyntaxError",
                    line=exc.lineno,
                    message=exc.msg,
                    hint=_ERROR_GUIDANCE["SyntaxError"],
                )
        return DebugVisualizeResponse(
            engine="simulated",
            language=payload.language,
            steps=steps,
            stdout="",
            stderr="",
            status=None,
            error=error,
            note=(
                "Server outline only. The browser loads the Pyodide engine for real Python step "
                "traces; other languages show this simulated visualization until native engines "
                "ship."
            ),
        )
