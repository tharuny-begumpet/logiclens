import type { ProgrammingLanguage } from "./auth";

export type ProblemStatusValue = "unsolved" | "in_progress" | "solved";
export type RecommendationSource = "gemini" | "openai" | "fallback";
export type RoadmapNodeState = "locked" | "unlocked" | "completed";
export type RevisionReasonKey =
  | "high_hint_usage"
  | "incorrect_attempts"
  | "slow_thinking"
  | "weak_topic";
export type ProblemDifficultyValue = "beginner" | "easy" | "medium" | "hard";

export interface ProblemListItem {
  id: number;
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
  languages: string[];
  tags: string[];
  is_custom: boolean;
  status: ProblemStatusValue;
}

export interface PaginatedProblemsResponse {
  items: ProblemListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_data: boolean;
}

export interface AttemptSummary {
  attempts_count: number;
  hints_used_total: number;
  best_stage_reached: number | null;
  last_attempt_at: string | null;
}

export interface ProblemDetailResponse {
  id: number;
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
  languages: string[];
  description: string;
  constraints: string[];
  examples: Array<Record<string, string>>;
  status: ProblemStatusValue;
  attempt_summary: AttemptSummary;
}

export interface RoadmapProblemItem {
  id: number;
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
  status: ProblemStatusValue;
}

export interface RoadmapNode {
  order: number;
  topic: string;
  state: RoadmapNodeState;
  mastery_percent: number;
  problems: RoadmapProblemItem[];
}

export interface RoadmapResponse {
  nodes: RoadmapNode[];
  completed_count: number;
  unlocked_count: number;
  current_topic: string | null;
  has_data: boolean;
}

export interface RecommendedProblemCard {
  id: number;
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
}

export interface RecommendationResponse {
  next_problem: RecommendedProblemCard | null;
  next_topic: string;
  next_pattern: string;
  recommended_difficulty: ProblemDifficultyValue;
  mock_interview_prompt: string;
  reason: string;
  source: RecommendationSource;
  generated_at: string;
}

export interface RevisionItem {
  id: number;
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
  status: ProblemStatusValue;
  reasons: RevisionReasonKey[];
}

export interface RevisionQueueResponse {
  items: RevisionItem[];
  has_data: boolean;
}

export interface ProblemListParams {
  language?: ProgrammingLanguage;
  difficulty?: ProblemDifficultyValue;
  topic?: string;
  pattern?: string;
  status?: ProblemStatusValue;
  search?: string;
  page?: number;
  page_size?: number;
}

export const DIFFICULTY_OPTIONS: ReadonlyArray<{
  value: ProblemDifficultyValue;
  label: string;
}> = [
  { value: "beginner", label: "Beginner" },
  { value: "easy", label: "Easy" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Hard" },
];

export const PROBLEM_STATUS_OPTIONS: ReadonlyArray<{
  value: ProblemStatusValue;
  label: string;
}> = [
  { value: "unsolved", label: "Unsolved" },
  { value: "in_progress", label: "In Progress" },
  { value: "solved", label: "Solved" },
];

export const ROADMAP_TOPIC_OPTIONS: ReadonlyArray<string> = [
  "Basics",
  "Loops",
  "Functions",
  "Strings",
  "Arrays",
  "Hash Maps",
  "Sliding Window",
  "Trees",
  "Graphs",
  "Dynamic Programming",
];

export const BEGINNER_TOPICS: ReadonlyArray<string> = [
  "Variables and Input/Output",
  "Data Types",
  "Operators",
  "Conditional Statements",
  "Loops",
  "Strings",
  "Lists",
  "Tuples",
  "Sets",
  "Dictionaries",
  "Functions",
  "Basic Recursion",
  "Pattern Printing",
  "Searching",
  "Simple Array Problems",
  "Basic Math Problems",
  "File Handling (basic)",
  "Exception Handling (basic)",
];

const BEGINNER_TOPIC_SET: ReadonlySet<string> = new Set(BEGINNER_TOPICS);

export function isBeginnerTopic(topic: string): boolean {
  return BEGINNER_TOPIC_SET.has(topic);
}

export const TOPIC_FILTER_OPTIONS: ReadonlyArray<string> = Array.from(
  new Set([
    "Variables",
    "Input / Output",
    "Operators",
    "Conditions",
    "Loops",
    "Patterns",
    "Functions",
    "Recursion",
    "Lists",
    "Tuples",
    "Dictionaries",
    "Sets",
    "Strings",
    "File Handling",
    "OOP",
    "Exception Handling",
    "Regex",
    "Pandas",
    "NumPy",
    "SQL",
    "DSA",
    ...BEGINNER_TOPICS,
    ...ROADMAP_TOPIC_OPTIONS,
  ])
);

export const PATTERN_OPTIONS: ReadonlyArray<string> = [
  "Arrays",
  "Strings",
  "Linked Lists",
  "Stacks",
  "Queues",
  "Trees",
  "Graphs",
  "Recursion",
  "Sliding Window",
  "Dynamic Programming",
  "Greedy",
  "BFS/DFS",
];

export const REVISION_REASON_LABELS: Record<RevisionReasonKey, string> = {
  high_hint_usage: "High Hint Usage",
  incorrect_attempts: "Incorrect Attempts",
  slow_thinking: "Slow Thinking",
  weak_topic: "Weak Topic",
};
