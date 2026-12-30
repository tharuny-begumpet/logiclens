export type TimeframeValue = "all_time" | "weekly";

export interface LeaderboardEntry {
  rank: number;
  user_id: number;
  display_name: string;
  active_title: string | null;
  xp: number;
  current_streak: number;
  problems_solved: number;
  worlds_escaped: number;
}

export interface LeaderboardResponse {
  items: LeaderboardEntry[];
  timeframe: TimeframeValue;
  total: number;
  own_rank: LeaderboardEntry | null;
}

export interface AchievementItem {
  id: number;
  slug: string;
  name: string;
  description: string;
  category: string;
  icon: string;
  xp_reward: number;
  coin_reward: number;
  title_reward: string | null;
  unlocked: boolean;
  unlocked_at: string | null;
  progress_hint: string;
}

export interface AchievementListResponse {
  items: AchievementItem[];
  unlocked_count: number;
}
