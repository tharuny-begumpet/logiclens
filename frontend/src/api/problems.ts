import { apiClient } from "./client";
import type { PaginatedProblemsResponse, ProblemDetailResponse, ProblemListParams } from "../types/problems";

export async function getProblems(
  params: ProblemListParams
): Promise<PaginatedProblemsResponse> {
  const { data } = await apiClient.get<PaginatedProblemsResponse>("/problems", {
    params,
  });
  return data;
}

export async function getProblemDetail(problemId: number): Promise<ProblemDetailResponse> {
  const { data } = await apiClient.get<ProblemDetailResponse>(`/problems/${problemId}`);
  return data;
}
