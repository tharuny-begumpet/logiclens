import { apiClient } from "./client";
import type { ProgrammingLanguage } from "../types/auth";
import type {
  CoachTurnResponse,
  ExecutionResultResponse,
  ExplainScorecardResponse,
  SocraticFeedbackResponse,
  Stage2ValidationResponse,
  SubmitResultResponse,
  UnderstandResultResponse,
  UnderstandSubmitPayload,
  WorkspaceHintResponse,
  WorkspacePersonaValue,
  WorkspaceSessionResponse,
} from "../types/workspace";

export async function getWorkspaceSession(problemId: number): Promise<WorkspaceSessionResponse> {
  const { data } = await apiClient.get<WorkspaceSessionResponse>(
    `/workspace/problems/${problemId}/session`
  );
  return data;
}

export async function updateWorkspacePersona(
  problemId: number,
  persona: WorkspacePersonaValue
): Promise<WorkspaceSessionResponse> {
  const { data } = await apiClient.patch<WorkspaceSessionResponse>(
    `/workspace/problems/${problemId}/persona`,
    { persona }
  );
  return data;
}

export async function submitUnderstand(
  problemId: number,
  payload: UnderstandSubmitPayload
): Promise<UnderstandResultResponse> {
  const { data } = await apiClient.post<UnderstandResultResponse>(
    `/workspace/problems/${problemId}/understand`,
    payload
  );
  return data;
}

export async function requestWorkspaceHint(
  problemId: number,
  stage?: number | null
): Promise<WorkspaceHintResponse> {
  const { data } = await apiClient.post<WorkspaceHintResponse>(
    `/workspace/problems/${problemId}/hint`,
    { stage: stage ?? null }
  );
  return data;
}

export async function submitStage1(
  problemId: number,
  payload: { pattern: string; data_structure: string; approach: string }
): Promise<SocraticFeedbackResponse> {
  const { data } = await apiClient.post<SocraticFeedbackResponse>(
    `/workspace/problems/${problemId}/stage1`,
    payload
  );
  return data;
}

export async function submitExplain(
  problemId: number,
  payload: { explanation_text: string }
): Promise<ExplainScorecardResponse> {
  const { data } = await apiClient.post<ExplainScorecardResponse>(
    `/workspace/problems/${problemId}/explain`,
    payload
  );
  return data;
}

export async function submitStage2(
  problemId: number,
  payload: {
    algorithm_steps: string[];
    pseudocode: string;
    time_complexity: string;
    space_complexity: string;
  }
): Promise<Stage2ValidationResponse> {
  const { data } = await apiClient.post<Stage2ValidationResponse>(
    `/workspace/problems/${problemId}/stage2`,
    payload
  );
  return data;
}

export async function sendCoachMessage(
  problemId: number,
  payload: { message: string }
): Promise<CoachTurnResponse> {
  const { data } = await apiClient.post<CoachTurnResponse>(
    `/workspace/problems/${problemId}/coach`,
    payload
  );
  return data;
}

export async function runWorkspaceCode(
  problemId: number,
  payload: { language?: ProgrammingLanguage | null; code: string; stdin?: string | null }
): Promise<ExecutionResultResponse> {
  const { data } = await apiClient.post<ExecutionResultResponse>(
    `/workspace/problems/${problemId}/run`,
    payload
  );
  return data;
}

export async function submitWorkspaceCode(
  problemId: number,
  payload: { language?: ProgrammingLanguage | null; code: string }
): Promise<SubmitResultResponse> {
  const { data } = await apiClient.post<SubmitResultResponse>(
    `/workspace/problems/${problemId}/submit`,
    payload
  );
  return data;
}
