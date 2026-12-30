import { apiClient } from "./client";
import type {
  InterviewDetailResponse,
  InterviewDifficultyValue,
  InterviewListResponse,
  InterviewPersonaValue,
  InterviewTurnResponse,
} from "../types/interview";

export async function startInterview(payload: {
  problem_id?: number | null;
  difficulty?: InterviewDifficultyValue | null;
  persona?: InterviewPersonaValue;
}): Promise<InterviewDetailResponse> {
  const { data } = await apiClient.post<InterviewDetailResponse>("/interviews", payload);
  return data;
}

export async function sendInterviewTurn(
  sessionId: number,
  response: string
): Promise<InterviewTurnResponse> {
  const { data } = await apiClient.post<InterviewTurnResponse>(
    `/interviews/${sessionId}/turn`,
    { response }
  );
  return data;
}

export async function finishInterview(sessionId: number): Promise<InterviewDetailResponse> {
  const { data } = await apiClient.post<InterviewDetailResponse>(
    `/interviews/${sessionId}/finish`
  );
  return data;
}

export async function listInterviews(): Promise<InterviewListResponse> {
  const { data } = await apiClient.get<InterviewListResponse>("/interviews");
  return data;
}

export async function getInterview(sessionId: number): Promise<InterviewDetailResponse> {
  const { data } = await apiClient.get<InterviewDetailResponse>(`/interviews/${sessionId}`);
  return data;
}
