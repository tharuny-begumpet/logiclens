import { apiClient } from "./client";
import type {
  AchievementListResponse,
  LeaderboardResponse,
  TimeframeValue,
} from "../types/gamification";

export async function getLeaderboard(
  timeframe: TimeframeValue = "all_time",
  limit = 20
): Promise<LeaderboardResponse> {
  const { data } = await apiClient.get<LeaderboardResponse>("/gamification/leaderboard", {
    params: { timeframe, limit },
  });
  return data;
}

export async function getAchievements(): Promise<AchievementListResponse> {
  const { data } = await apiClient.get<AchievementListResponse>("/gamification/achievements");
  return data;
}

export async function equipTitle(title: string): Promise<{ active_title: string }> {
  const { data } = await apiClient.patch<{ active_title: string }>(
    "/gamification/profile/title",
    { title }
  );
  return data;
}
