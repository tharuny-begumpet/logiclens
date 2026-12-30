export type CodingLanguageValue = "python" | "java" | "c" | "cpp" | "javascript";
export type CodeItemKind = "bookmark" | "solution";
export type EvaluationStatusValue = "accepted" | "partial" | "rejected";
type SourceValue = "gemini" | "openai" | "fallback";
type StageCorrection = { what_wrong: string | null; why_wrong: string | null; how_to_correct: string | null };

interface WorkspaceSessionLike {
  session_id: number;
  problem: {
    id: number;
    title: string;
    difficulty: string;
    topic: string;
    pattern_category: string;
    languages: string[];
    description: string;
    constraints: string[];
    examples: Array<Record<string, string>>;
    starter_template: string | null;
    test_cases: Array<{ input: string; expected_output: string }>;
    tags: string[];
    is_custom: boolean;
    has_solution: boolean;
  };
}

export interface CustomProblemCreatePayload {
  title: string;
  description: string;
  sample_input?: string | null;
  sample_output?: string | null;
  constraints?: string | null;
  language?: CodingLanguageValue;
}

export interface CustomProblemCreateResponse {
  session: WorkspaceSessionLike;
  derived_tags: string[];
  derived_difficulty: string | null;
}

export interface SolutionRevealResponse {
  problem_id: number;
  title: string;
  language: string;
  solution_code: string;
  tags: string[];
}

export interface DebugAnalyzeResponse {
  syntax_errors: string[];
  logical_errors: string[];
  runtime_errors: string[];
  wrong_output_notes: string[];
  edge_case_notes: string[];
  complexity: string;
  practice_issues: string[];
  summary: string;
  source: SourceValue;
}

export interface DebugHintResponse {
  level: number;
  clue: string;
  correction: StageCorrection | null;
  code: string | null;
  source: SourceValue;
}

export interface DebugExplainResponse {
  explanation: string;
  source: SourceValue;
}

export interface TraceStep {
  order: number;
  line: number;
  event: "line" | "call" | "return" | "exception" | "output";
  locals: Record<string, string>;
  call_stack: string[];
  loop_iteration: number | null;
  condition_result: boolean | null;
  output_delta: string | null;
}

export interface TraceErrorInfo {
  type: string;
  line: number | null;
  message: string | null;
  expected: string | null;
  actual: string | null;
  hint: string | null;
}

export interface DebugVisualizeResponse {
  engine: "pyodide" | "simulated";
  language: string;
  steps: TraceStep[];
  stdout: string;
  stderr: string;
  status: string | null;
  error: TraceErrorInfo | null;
  note: string | null;
}

export interface MentorResponse {
  logic_explanation: string;
  mistakes: string[];
  next_hint_level: number | null;
  complexity: string;
  alternative_approach: string | null;
  interview_questions: string[];
  related_concepts: string[];
  similar_problems: string[];
  practice_recommendations: string[];
  source: SourceValue;
}

export interface CodeItemResponse {
  id: number;
  kind: CodeItemKind;
  problem_id: number | null;
  title: string;
  language: string;
  code: string;
  tags: string[];
}

export interface CodeItemListResponse {
  items: CodeItemResponse[];
  has_data: boolean;
}

export const CODING_LANGUAGE_OPTIONS: ReadonlyArray<{
  value: CodingLanguageValue;
  label: string;
}> = [
  { value: "python", label: "Python" },
  { value: "java", label: "Java" },
  { value: "c", label: "C" },
  { value: "cpp", label: "C++" },
  { value: "javascript", label: "JavaScript" },
];

export const ERROR_TYPE_GUIDANCE: Record<string, string> = {
  TypeError: "Both operands must be compatible types (int with int, or str with str).",
  IndexError: "Check the last valid index (len - 1) before accessing an element.",
  KeyError: "Use .get(key, default) or membership checks before dictionary access.",
  NameError: "Define or import the name before use; check spelling and scope.",
  AttributeError: "Confirm the object actually exposes that attribute for its type.",
  ValueError: "Validate the value's shape or range before converting it.",
  IndentationError: "Align indentation with the surrounding block exactly.",
  SyntaxError: "Compare the statement against the language grammar for that line.",
  ZeroDivisionError: "Guard the divisor against zero before dividing.",
  ImportError: "Verify the module name and that the dependency is installed.",
};
