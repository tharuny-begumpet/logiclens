export interface StudentSummary {
  id: number;
  full_name: string;
  email: string;
  xp: number;
  current_streak: number;
  problems_solved: number;
  weak_patterns: string[];
  interview_readiness: number;
  last_active_date: string | null;
}

export interface StudentListResponse {
  items: StudentSummary[];
  has_data: boolean;
}

export interface DnaTrait {
  key: string;
  label: string;
  score: number;
}

export interface ReplaySummaryMini {
  id: number;
  problem_title: string;
  pattern: string | null;
  status: string;
  hints_used: number;
  created_at: string;
}

export interface JournalSummaryMini {
  id: number;
  title: string;
  pattern_category: string | null;
  confidence_rating: number | null;
  created_at: string;
}

export interface InterviewSummaryMini {
  id: number;
  problem_title: string;
  persona: string;
  status: string;
  overall_score: number | null;
  started_at: string;
}

export interface StudentDetailResponse {
  summary: StudentSummary;
  logic_dna_traits: DnaTrait[];
  recent_replays: ReplaySummaryMini[];
  recent_journals: JournalSummaryMini[];
  recent_interviews: InterviewSummaryMini[];
}
