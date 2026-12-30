import { apiClient } from "./client";
import type {
  WeeklyReportListResponse,
  WeeklyReportResponse,
} from "../types/report";

export async function generateWeeklyReport(): Promise<WeeklyReportResponse> {
  const { data } = await apiClient.post<WeeklyReportResponse>("/reports/weekly/generate");
  return data;
}

export async function getLatestWeeklyReport(): Promise<WeeklyReportResponse> {
  const { data } = await apiClient.get<WeeklyReportResponse>("/reports/weekly/latest");
  return data;
}

export async function listWeeklyReports(): Promise<WeeklyReportListResponse> {
  const { data } = await apiClient.get<WeeklyReportListResponse>("/reports/weekly");
  return data;
}
