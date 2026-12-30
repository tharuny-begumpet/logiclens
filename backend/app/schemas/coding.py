"""Pydantic v2 schemas for the Coding Workspace module."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.workspace import (
    ExecutionResultResponse,
    StageCorrection,
    WorkspaceSessionResponse,
)

SourceValue = Literal["gemini", "openai", "fallback"]
EvaluationStatusValue = Literal["accepted", "partial", "rejected"]
CodeItemKind = Literal["bookmark", "solution"]
CodingLanguageValue = Literal["python", "java", "c", "cpp", "javascript"]


class CustomProblemCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=20000)
    sample_input: str | None = Field(default=None, max_length=4000)
    sample_output: str | None = Field(default=None, max_length=4000)
    constraints: str | None = Field(default=None, max_length=4000)
    language: CodingLanguageValue = "python"


class CustomProblemCreateResponse(BaseModel):
    session: WorkspaceSessionResponse
    derived_tags: list[str] = []
    derived_difficulty: str | None = None


class SolutionRevealResponse(BaseModel):
    problem_id: int
    title: str
    language: str
    solution_code: str
    tags: list[str]


class DebugAnalyzeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: CodingLanguageValue = "python"
    problem_statement: str | None = Field(default=None, max_length=8000)
    sample_input: str | None = Field(default=None, max_length=4000)
    expected_output: str | None = Field(default=None, max_length=4000)


class DebugAnalyzeResponse(BaseModel):
    syntax_errors: list[str] = []
    logical_errors: list[str] = []
    runtime_errors: list[str] = []
    wrong_output_notes: list[str] = []
    edge_case_notes: list[str] = []
    complexity: str = "O(n)"
    practice_issues: list[str] = []
    summary: str
    source: SourceValue


class DebugHintRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: CodingLanguageValue = "python"
    level: int = Field(ge=1, le=6)
    problem_statement: str | None = Field(default=None, max_length=8000)
    analysis_summary: str | None = Field(default=None, max_length=4000)
    reveal_code: bool = False


class DebugHintResponse(BaseModel):
    level: int = Field(ge=1, le=6)
    clue: str
    correction: StageCorrection | None = None
    code: str | None = None
    source: SourceValue


class DebugExplainRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: CodingLanguageValue = "python"
    problem_statement: str | None = Field(default=None, max_length=8000)


class DebugExplainResponse(BaseModel):
    explanation: str
    source: SourceValue


class DebugRunRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: CodingLanguageValue = "python"
    sample_input: str | None = Field(default=None, max_length=4000)
    expected_output: str | None = Field(default=None, max_length=4000)


class DebugVisualizeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: CodingLanguageValue = "python"
    sample_input: str | None = Field(default=None, max_length=2000)


class TraceStep(BaseModel):
    order: int = Field(ge=1)
    line: int = Field(ge=1)
    event: Literal["line", "call", "return", "exception", "output"]
    locals: dict[str, str] = {}
    call_stack: list[str] = []
    loop_iteration: int | None = None
    condition_result: bool | None = None
    output_delta: str | None = None


class TraceErrorInfo(BaseModel):
    type: str
    line: int | None = None
    message: str | None = None
    expected: str | None = None
    actual: str | None = None
    hint: str | None = None


class DebugVisualizeResponse(BaseModel):
    engine: Literal["pyodide", "simulated"]
    language: str
    steps: list[TraceStep]
    stdout: str = ""
    stderr: str = ""
    status: Literal["accepted", "wrong_answer", "runtime_error", "timeout", "compile_error"] | None = None
    error: TraceErrorInfo | None = None
    note: str | None = None


class MentorRequest(BaseModel):
    problem_id: int | None = None
    code: str | None = Field(default=None, max_length=50000)
    stage: str | None = Field(default=None, max_length=64)
    hint_level: int | None = Field(default=None, ge=1, le=6)


class MentorResponse(BaseModel):
    logic_explanation: str
    mistakes: list[str] = []
    next_hint_level: int | None = None
    complexity: str = "O(n)"
    alternative_approach: str | None = None
    interview_questions: list[str] = []
    related_concepts: list[str] = []
    similar_problems: list[str] = []
    practice_recommendations: list[str] = []
    source: SourceValue


class CodeItemCreateRequest(BaseModel):
    kind: CodeItemKind
    problem_id: int | None = None
    title: str = Field(min_length=1, max_length=200)
    language: CodingLanguageValue = "python"
    code: str = Field(min_length=1, max_length=50000)
    tags: list[str] = []


class CodeItemResponse(BaseModel):
    id: int
    kind: CodeItemKind
    problem_id: int | None = None
    title: str
    language: str
    code: str
    tags: list[str]


class CodeItemListResponse(BaseModel):
    items: list[CodeItemResponse]
    has_data: bool


class EvaluationSummary(BaseModel):
    status: EvaluationStatusValue
    passed_cases: int = Field(ge=0)
    total_cases: int = Field(ge=0)
    verdict_summary: str
