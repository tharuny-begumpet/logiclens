import type { ProblemDifficultyValue } from "./problems";
import type { ProgrammingLanguage, UserRole } from "./auth";

export interface PlatformOverview {
  total_users: number;
  students: number;
  mentors: number;
  admins: number;
  total_problems: number;
  total_replays: number;
  total_interviews: number;
  total_escapes: number;
  active_users_this_week: number;
}

export interface UserAdminItem {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  xp: number;
  is_active: boolean;
  created_at: string;
}

export interface UserListResponse {
  items: UserAdminItem[];
}

export interface ProblemCreatePayload {
  slug: string;
  title: string;
  difficulty: ProblemDifficultyValue;
  pattern_category: string;
  topic: string;
  languages: ProgrammingLanguage[];
  description: string;
  constraints?: string[];
  examples?: Array<Record<string, string>>;
  starter_templates?: Record<string, string>;
  test_cases?: Array<{ input: string; expected_output: string }>;
  is_published?: boolean;
}

export interface ProblemUpdatePayload {
  title?: string;
  difficulty?: ProblemDifficultyValue;
  pattern_category?: string;
  topic?: string;
  languages?: ProgrammingLanguage[];
  description?: string;
  is_published?: boolean;
}

export interface AchievementCreatePayload {
  slug: string;
  name: string;
  description: string;
  category: string;
  icon: string;
  xp_reward?: number;
  coin_reward?: number;
  title_reward?: string | null;
  criteria_json: Record<string, unknown>;
  is_active?: boolean;
}

export interface AchievementUpdatePayload {
  name?: string;
  description?: string;
  category?: string;
  icon?: string;
  xp_reward?: number;
  coin_reward?: number;
  title_reward?: string | null;
  criteria_json?: Record<string, unknown>;
  is_active?: boolean;
}

export interface AdminMutationResult {
  id: number;
  slug: string;
  name?: string;
  title?: string;
}
