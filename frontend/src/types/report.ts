export type SourceValue = "gemini" | "openai" | "fallback";

export interface WeeklyReportResponse {
  id: number;
  week_start: string;
  week_end: string;
  problems_solved: number;
  replays_count: number;
  journals_count: number;
  logic_score_delta: number;
  confidence_delta: number;
  most_improved_topic: string | null;
  focus_areas: string[];
  ai_summary: string;
  source: SourceValue;
  created_at: string;
}

export interface WeeklyReportListResponse {
  items: WeeklyReportResponse[];
  has_data: boolean;
}
