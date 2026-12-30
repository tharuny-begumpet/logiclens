import { apiClient } from "./client";
import type { ReplayDetailResponse, ReplayListResponse } from "../types/reflections";

export async function listReplays(params?: {
  problem_id?: number;
  pattern?: string;
}): Promise<ReplayListResponse> {
  const { data } = await apiClient.get<ReplayListResponse>("/replays", { params });
  return data;
}

export async function getReplay(replayId: number): Promise<ReplayDetailResponse> {
  const { data } = await apiClient.get<ReplayDetailResponse>(`/replays/${replayId}`);
  return data;
}
