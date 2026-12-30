import { apiClient } from "./client";
import type {
  DashboardProgressResponse,
  DashboardSummaryResponse,
  LogicDnaResponse,
  PatternMasteryResponse,
  ProgressRange,
} from "../types/dashboard";

export async function getDashboardSummary(): Promise<DashboardSummaryResponse> {
  const { data } = await apiClient.get<DashboardSummaryResponse>("/dashboard/summary");
  return data;
}

export async function getLogicDna(): Promise<LogicDnaResponse> {
  const { data } = await apiClient.get<LogicDnaResponse>("/dashboard/logic-dna");
  return data;
}

export async function getPatternMastery(): Promise<PatternMasteryResponse> {
  const { data } = await apiClient.get<PatternMasteryResponse>("/dashboard/pattern-mastery");
  return data;
}

export async function getDashboardProgress(
  range: ProgressRange
): Promise<DashboardProgressResponse> {
  const { data } = await apiClient.get<DashboardProgressResponse>("/dashboard/progress", {
    params: { range },
  });
  return data;
}
