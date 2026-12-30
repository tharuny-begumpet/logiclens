export type InterviewPersonaValue = "teacher" | "interviewer" | "socratic" | "game_master";
export type InterviewStatusValue = "in_progress" | "completed" | "abandoned";
export type InterviewDifficultyValue = "easy" | "medium" | "hard";
export type SourceValue = "gemini" | "openai" | "fallback";

export interface TranscriptMessage {
  role: "interviewer" | "student";
  text: string;
  at: string;
}

export interface InterviewSessionSummary {
  id: number;
  problem_id: number;
  problem_title: string;
  problem_pattern: string;
  problem_difficulty: string;
  persona: InterviewPersonaValue;
  status: InterviewStatusValue;
  started_at: string;
  completed_at: string | null;
  turns: number;
  overall_score: number | null;
}

export interface InterviewScorecard {
  communication: number;
  logic: number;
  algorithm_selection: number;
  data_structures: number;
  optimization: number;
  confidence: number;
  overall: number;
  strengths: string[];
  improvements: string[];
}

export interface InterviewDetailResponse {
  summary: InterviewSessionSummary;
  transcript: TranscriptMessage[];
  scorecard: InterviewScorecard | null;
  feedback_summary: string | null;
  readiness_delta: number;
  source: SourceValue;
}

export interface InterviewListResponse {
  items: InterviewSessionSummary[];
  has_data: boolean;
}

export interface InterviewTurnResponse {
  transcript: TranscriptMessage[];
  source: SourceValue;
}

export const INTERVIEW_PERSONA_OPTIONS: ReadonlyArray<{
  value: InterviewPersonaValue;
  label: string;
}> = [
  { value: "interviewer", label: "Technical Interviewer" },
  { value: "teacher", label: "Teacher" },
  { value: "socratic", label: "Socratic Mentor" },
  { value: "game_master", label: "Game Master" },
];

export const INTERVIEW_DIFFICULTY_OPTIONS: ReadonlyArray<{
  value: InterviewDifficultyValue;
  label: string;
}> = [
  { value: "easy", label: "Easy" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Hard" },
];

export const SCORECARD_DIMENSIONS: ReadonlyArray<{
  key: keyof InterviewScorecard;
  label: string;
}> = [
  { key: "communication", label: "Communication" },
  { key: "logic", label: "Logic" },
  { key: "algorithm_selection", label: "Algorithm Selection" },
  { key: "data_structures", label: "Data Structures" },
  { key: "optimization", label: "Optimization" },
  { key: "confidence", label: "Confidence" },
];
