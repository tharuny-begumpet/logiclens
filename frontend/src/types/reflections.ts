export type SourceValue = "gemini" | "openai" | "fallback";
export type ReplayStatusValue = "in_progress" | "completed" | "abandoned";

export interface ReplayTimelineStep {
  order: number;
  title: string;
  detail: string;
}

export interface ReplaySummaryItem {
  id: number;
  problem_id: number;
  problem_title: string;
  problem_pattern: string;
  problem_difficulty: string;
  pattern: string | null;
  status: ReplayStatusValue;
  hints_used: number;
  duration_seconds: number | null;
  created_at: string;
}

export interface ReplayListResponse {
  items: ReplaySummaryItem[];
  has_data: boolean;
}

export interface ReplayInsight {
  message: string;
  focus_pattern: string;
  source: SourceValue;
}

export interface ReplayDetailResponse {
  summary: ReplaySummaryItem;
  steps: ReplayTimelineStep[];
  insight: ReplayInsight;
}

export interface JournalAISummary {
  key_insight: string;
  common_pitfall: string;
  review_tip: string;
  source: SourceValue;
}

export interface JournalEntryItem {
  id: number;
  problem_id: number | null;
  problem_title: string | null;
  pattern_category: string | null;
  topic: string | null;
  title: string;
  what_clicked: string;
  mistakes_made: string | null;
  key_takeaway: string | null;
  ai_summary: JournalAISummary;
  confidence_rating: number | null;
  created_at: string;
  updated_at: string;
}

export interface JournalListResponse {
  items: JournalEntryItem[];
  has_data: boolean;
}

export interface JournalCreatePayload {
  problem_id: number;
  what_clicked: string;
  mistakes_made?: string | null;
  key_takeaway?: string | null;
  confidence_rating?: number | null;
}

export interface JournalUpdatePayload {
  what_clicked?: string;
  mistakes_made?: string | null;
  key_takeaway?: string | null;
  confidence_rating?: number | null;
}

export interface SubmitPrompts {
  view_replay: boolean;
  write_journal: boolean;
}
