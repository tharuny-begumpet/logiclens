export type PatternStatus = "strong" | "developing" | "focus";
export type ProgressRange = "7d" | "30d" | "90d";
export type InsightSource = "gemini" | "openai" | "fallback";

export interface DailyChallengeCard {
  id: number;
  slug: string;
  title: string;
  difficulty: string;
  pattern_category: string;
}

export interface RecentActivityItem {
  id: string;
  activity_type: "replay" | "journal";
  title: string;
  subtitle: string;
  pattern_category: string | null;
  status: string | null;
  timestamp: string;
}

export interface DailyAIInsight {
  message: string;
  focus_pattern: string;
  socratic_question: string;
  source: InsightSource;
  persona: string;
  generated_at: string;
}

export interface DashboardSummaryResponse {
  logic_score: number;
  xp: number;
  coins: number;
  current_streak: number;
  longest_streak: number;
  interview_readiness: number;
  daily_challenge: DailyChallengeCard | null;
  strong_topics: string[];
  weak_topics: string[];
  recent_activity: RecentActivityItem[];
  daily_ai_insight: DailyAIInsight;
  is_new_user: boolean;
}

export interface LogicDnaTrait {
  key: string;
  label: string;
  score: number;
}

export interface PatternStrengthItem {
  pattern: string;
  mastery_percent: number;
  status: PatternStatus;
}

export interface LogicDnaResponse {
  dominant_archetype: string;
  coaching_message: string;
  next_milestone: string;
  traits: LogicDnaTrait[];
  pattern_profile: PatternStrengthItem[];
  has_data: boolean;
}

export interface PatternMasteryResponse {
  patterns: PatternStrengthItem[];
  average_mastery: number;
  strongest_pattern: string | null;
  focus_pattern: string | null;
  total_patterns: number;
  has_data: boolean;
}

export interface ProgressPoint {
  date: string;
  logic_score: number;
  confidence_score: number;
  thinking_speed_score: number;
  hint_dependency_score: number;
  interview_readiness: number;
  xp_earned: number;
  coins_earned: number;
  problems_attempted: number;
  problems_completed: number;
}

export interface ProgressDeltas {
  logic_score: number;
  confidence_score: number;
  thinking_speed_score: number;
  hint_dependency_score: number;
  interview_readiness: number;
}

export interface DashboardProgressResponse {
  range: ProgressRange;
  start_date: string;
  end_date: string;
  has_data: boolean;
  series: ProgressPoint[];
  deltas: ProgressDeltas;
}
