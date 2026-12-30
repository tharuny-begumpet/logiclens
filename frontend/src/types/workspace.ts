import type { ProgrammingLanguage } from "./auth";
import type { SubmitPrompts } from "./reflections";

export type WorkspacePersonaValue = "teacher" | "interviewer" | "socratic" | "game_master";
export type WorkspaceStatusValue = "in_progress" | "completed" | "abandoned";
export type SourceValue = "gemini" | "openai" | "fallback";
export type ExecutionProviderValue = "judge0" | "piston" | "sandbox";
export type ExecutionStatusValue =
  | "accepted"
  | "wrong_answer"
  | "runtime_error"
  | "timeout"
  | "compile_error";
export type ComplexityValue =
  | "O(1)"
  | "O(log n)"
  | "O(n)"
  | "O(n log n)"
  | "O(n^2)"
  | "O(n^3)"
  | "O(2^n)";

export interface WorkspaceProblemCard {
  id: number;
  slug: string;
  title: string;
  difficulty: string;
  pattern_category: string;
  topic: string;
  languages: string[];
  description: string;
  constraints: string[];
  examples: Array<Record<string, string>>;
  starter_template: string | null;
  test_cases: Array<{ input: string; expected_output: string }>;
  tags: string[];
  is_custom: boolean;
  has_solution: boolean;
}

export interface StageCorrection {
  what_wrong: string | null;
  why_wrong: string | null;
  how_to_correct: string | null;
}

export interface UnderstandSubmitPayload {
  input_desc: string;
  output_desc: string;
  constraints_desc: string;
  objective_desc: string;
}

export interface UnderstandResultResponse {
  passed: boolean;
  message: string;
  correction: StageCorrection | null;
  source: SourceValue;
}

export interface WorkspaceHintResponse {
  clue: string;
  level: number;
  hints_used: number;
  source: SourceValue;
}

export interface WorkspaceSessionResponse {
  session_id: number;
  problem: WorkspaceProblemCard;
  current_stage: number;
  understand_passed: boolean;
  explain_unlocked: boolean;
  stage2_unlocked: boolean;
  stage3_unlocked: boolean;
  persona: WorkspacePersonaValue;
  language: ProgrammingLanguage;
  hints_used: number;
  status: WorkspaceStatusValue;
  pattern_choice: string | null;
  data_structure_choice: string | null;
  approach_choice: string | null;
  explanation_text: string | null;
  algorithm_steps: string[] | null;
  pseudocode: string | null;
  time_complexity: string | null;
  space_complexity: string | null;
  last_code: string | null;
}

export interface SocraticFeedbackResponse {
  message: string;
  question: string;
  source: SourceValue;
  persona: string;
}

export interface ExplainScorecardResponse {
  logic_quality: number;
  completeness: number;
  missing_edge_cases: number;
  confidence: number;
  passed: boolean;
  feedback: string;
  correction: StageCorrection | null;
  source: SourceValue;
}

export interface Stage2ValidationResponse {
  valid: boolean;
  issues: string[];
  feedback: string;
  correction: StageCorrection | null;
  source: SourceValue;
}

export interface ExecutionCaseResult {
  index: number;
  input: string;
  expected_output: string | null;
  actual_output: string | null;
  passed: boolean;
}

export interface ExecutionResultResponse {
  provider: ExecutionProviderValue;
  status: ExecutionStatusValue;
  stdout: string;
  stderr: string;
  passed: number;
  total: number;
  time_ms: number | null;
  memory_kb: number | null;
  cases: ExecutionCaseResult[];
}

export interface ReviewSection {
  score: number;
  comment: string;
}

export interface CodeReviewResponse {
  logic: ReviewSection;
  optimization: ReviewSection;
  edge_cases: ReviewSection;
  best_practices: ReviewSection;
  summary: string;
  source: SourceValue;
}

export interface CoachTurnResponse {
  reply: string;
  hints_used: number;
  source: SourceValue;
}

export interface SubmitResultResponse {
  execution: ExecutionResultResponse;
  review: CodeReviewResponse;
  session_status: WorkspaceStatusValue;
  problem_status: string;
  evaluation_status: "accepted" | "partial" | "rejected";
  verdict_summary: string;
  strengths: string[];
  mistakes: string[];
  suggestions: string[];
  concepts_to_revise: string[];
  difficulty_rating: "Beginner" | "Easy" | "Medium" | "Hard";
  newly_unlocked_cards: string[];
  prompts: SubmitPrompts;
}

export const WORKSPACE_PERSONA_OPTIONS: ReadonlyArray<{
  value: WorkspacePersonaValue;
  label: string;
}> = [
  { value: "teacher", label: "Teacher" },
  { value: "interviewer", label: "Technical Interviewer" },
  { value: "socratic", label: "Socratic Mentor" },
  { value: "game_master", label: "Game Master" },
];

export const COMPLEXITY_OPTIONS: ReadonlyArray<ComplexityValue> = [
  "O(1)",
  "O(log n)",
  "O(n)",
  "O(n log n)",
  "O(n^2)",
  "O(n^3)",
  "O(2^n)",
];

export const DATA_STRUCTURE_OPTIONS: ReadonlyArray<string> = [
  "Array",
  "String",
  "Hash Map",
  "Set",
  "Stack",
  "Queue",
  "Deque",
  "Linked List",
  "Tree",
  "Graph",
  "Heap",
];

export const APPROACH_OPTIONS: ReadonlyArray<string> = [
  "Brute-force scan",
  "Frequency counting",
  "Two pointers",
  "Sliding window grow/shrink",
  "Prefix aggregation",
  "BFS traversal",
  "DFS traversal",
  "Recursion with memoization",
  "Greedy selection",
  "Divide and conquer",
];
