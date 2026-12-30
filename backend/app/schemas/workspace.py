"""Pydantic v2 schemas for the 3-stage LogicLens workspace."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

WorkspacePersonaValue = Literal["teacher", "interviewer", "socratic", "game_master"]
WorkspaceStatusValue = Literal["in_progress", "completed", "abandoned"]
SourceValue = Literal["gemini", "openai", "fallback"]
ExecutionProviderValue = Literal["judge0", "piston", "sandbox"]
ExecutionStatusValue = Literal[
    "accepted",
    "wrong_answer",
    "runtime_error",
    "timeout",
    "compile_error",
]
ComplexityValue = Literal[
    "O(1)",
    "O(log n)",
    "O(n)",
    "O(n log n)",
    "O(n^2)",
    "O(n^3)",
    "O(2^n)",
]


class StageCorrection(BaseModel):
    what_wrong: str | None = None
    why_wrong: str | None = None
    how_to_correct: str | None = None


class PersonaUpdateRequest(BaseModel):
    persona: WorkspacePersonaValue


class UnderstandSubmitRequest(BaseModel):
    input_desc: str = Field(min_length=3, max_length=2000)
    output_desc: str = Field(min_length=3, max_length=2000)
    constraints_desc: str = Field(min_length=3, max_length=2000)
    objective_desc: str = Field(min_length=3, max_length=2000)


class UnderstandResultResponse(BaseModel):
    passed: bool
    message: str
    correction: StageCorrection | None = None
    source: SourceValue


class WorkspaceHintRequest(BaseModel):
    stage: int | None = Field(default=None, ge=1, le=4)
    level: int | None = Field(default=None, ge=1, le=6)


class WorkspaceHintResponse(BaseModel):
    clue: str
    level: int = Field(ge=1, le=6)
    hints_used: int = Field(ge=0)
    source: SourceValue


class Stage1SubmitRequest(BaseModel):
    pattern: str = Field(min_length=1, max_length=100)
    data_structure: str = Field(min_length=1, max_length=100)
    approach: str = Field(min_length=1, max_length=200)


class ExplainRequest(BaseModel):
    explanation_text: str = Field(min_length=20, max_length=8000)


class Stage2SubmitRequest(BaseModel):
    algorithm_steps: list[str] = Field(default_factory=list, max_length=20)
    pseudocode: str = Field(min_length=1, max_length=8000)
    time_complexity: ComplexityValue
    space_complexity: ComplexityValue


class CoachMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    persona: WorkspacePersonaValue | None = None


class RunCodeRequest(BaseModel):
    language: str | None = None
    code: str = Field(min_length=1, max_length=50000)
    stdin: str | None = Field(default=None, max_length=10000)


class SubmitRequest(BaseModel):
    language: str | None = None
    code: str = Field(min_length=1, max_length=50000)


class WorkspaceProblemCard(BaseModel):
    id: int
    slug: str
    title: str
    difficulty: str
    pattern_category: str
    topic: str
    languages: list[str]
    description: str
    constraints: list[str]
    examples: list[dict[str, str]]
    starter_template: str | None = None
    test_cases: list[dict[str, str]]
    tags: list[str] = []
    is_custom: bool = False
    has_solution: bool = False


class WorkspaceSessionResponse(BaseModel):
    session_id: int
    problem: WorkspaceProblemCard
    current_stage: int = Field(ge=1, le=4)
    understand_passed: bool = False
    explain_unlocked: bool
    stage2_unlocked: bool
    stage3_unlocked: bool
    persona: WorkspacePersonaValue
    language: str
    hints_used: int = Field(ge=0)
    status: WorkspaceStatusValue
    pattern_choice: str | None = None
    data_structure_choice: str | None = None
    approach_choice: str | None = None
    explanation_text: str | None = None
    algorithm_steps: list[str] | None = None
    pseudocode: str | None = None
    time_complexity: str | None = None
    space_complexity: str | None = None
    last_code: str | None = None


class SocraticFeedbackResponse(BaseModel):
    message: str
    question: str
    source: SourceValue
    persona: str


class ExplainScorecardResponse(BaseModel):
    logic_quality: float = Field(ge=0, le=100)
    completeness: float = Field(ge=0, le=100)
    missing_edge_cases: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=100)
    passed: bool
    feedback: str
    correction: StageCorrection | None = None
    source: SourceValue


class Stage2ValidationResponse(BaseModel):
    valid: bool
    issues: list[str]
    feedback: str
    correction: StageCorrection | None = None
    source: SourceValue


class ExecutionCaseResult(BaseModel):
    index: int = Field(ge=0)
    input: str
    expected_output: str | None = None
    actual_output: str | None = None
    passed: bool


class ExecutionResultResponse(BaseModel):
    provider: ExecutionProviderValue
    status: ExecutionStatusValue
    stdout: str
    stderr: str
    passed: int = Field(ge=0)
    total: int = Field(ge=0)
    time_ms: float | None = None
    memory_kb: float | None = None
    cases: list[ExecutionCaseResult]


class ReviewSection(BaseModel):
    score: float = Field(ge=0, le=100)
    comment: str


class CodeReviewResponse(BaseModel):
    logic: ReviewSection
    optimization: ReviewSection
    edge_cases: ReviewSection
    best_practices: ReviewSection
    summary: str
    source: SourceValue


class CoachTurnResponse(BaseModel):
    reply: str
    hints_used: int = Field(ge=0)
    source: SourceValue


class SubmitPrompts(BaseModel):
    view_replay: bool = False
    write_journal: bool = False


class SubmitResultResponse(BaseModel):
    execution: ExecutionResultResponse
    review: CodeReviewResponse
    session_status: WorkspaceStatusValue
    problem_status: str
    evaluation_status: Literal["accepted", "partial", "rejected"] = "rejected"
    verdict_summary: str = ""
    strengths: list[str] = []
    mistakes: list[str] = []
    suggestions: list[str] = []
    concepts_to_revise: list[str] = []
    difficulty_rating: Literal["Beginner", "Easy", "Medium", "Hard"] = "Easy"
    newly_unlocked_cards: list[str] = []
    prompts: SubmitPrompts = SubmitPrompts()
