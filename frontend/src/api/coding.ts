import { apiClient } from "./client";
import type { MessageResponse } from "../types/auth";
import type {
  CodeItemKind,
  CodeItemListResponse,
  CodeItemResponse,
  CodingLanguageValue,
  CustomProblemCreatePayload,
  CustomProblemCreateResponse,
  DebugAnalyzeResponse,
  DebugExplainResponse,
  DebugHintResponse,
  DebugVisualizeResponse,
  MentorResponse,
  SolutionRevealResponse,
} from "../types/coding";
import type { ExecutionResultResponse } from "../types/workspace";

export async function createCustomProblem(
  payload: CustomProblemCreatePayload
): Promise<CustomProblemCreateResponse> {
  const { data } = await apiClient.post<CustomProblemCreateResponse>(
    "/coding/custom-problem",
    payload
  );
  return data;
}

export async function revealSolution(problemId: number): Promise<SolutionRevealResponse> {
  const { data } = await apiClient.get<SolutionRevealResponse>(
    `/coding/problems/${problemId}/solution`
  );
  return data;
}

export async function debugAnalyze(payload: {
  code: string;
  language: CodingLanguageValue;
  problem_statement?: string | null;
  sample_input?: string | null;
  expected_output?: string | null;
}): Promise<DebugAnalyzeResponse> {
  const { data } = await apiClient.post<DebugAnalyzeResponse>("/coding/debug/analyze", payload);
  return data;
}

export async function debugHint(payload: {
  code: string;
  language: CodingLanguageValue;
  level: number;
  problem_statement?: string | null;
  analysis_summary?: string | null;
  reveal_code?: boolean;
}): Promise<DebugHintResponse> {
  const { data } = await apiClient.post<DebugHintResponse>("/coding/debug/hint", payload);
  return data;
}

export async function debugExplain(payload: {
  code: string;
  language: CodingLanguageValue;
  problem_statement?: string | null;
}): Promise<DebugExplainResponse> {
  const { data } = await apiClient.post<DebugExplainResponse>("/coding/debug/explain", payload);
  return data;
}

export async function debugRun(payload: {
  code: string;
  language: CodingLanguageValue;
  sample_input?: string | null;
  expected_output?: string | null;
}): Promise<ExecutionResultResponse> {
  const { data } = await apiClient.post<ExecutionResultResponse>("/coding/debug/run", payload);
  return data;
}

export async function backendVisualize(payload: {
  code: string;
  language: CodingLanguageValue;
  sample_input?: string | null;
}): Promise<DebugVisualizeResponse> {
  const { data } = await apiClient.post<DebugVisualizeResponse>(
    "/coding/debug/visualize",
    payload
  );
  return data;
}

export async function fetchCodingMentor(payload: {
  problem_id?: number | null;
  code?: string | null;
  stage?: string | null;
  hint_level?: number | null;
}): Promise<MentorResponse> {
  const { data } = await apiClient.post<MentorResponse>("/coding/mentor", payload);
  return data;
}

export async function listCodeLibrary(kind?: CodeItemKind): Promise<CodeItemListResponse> {
  const { data } = await apiClient.get<CodeItemListResponse>("/coding/library", {
    params: kind ? { kind } : undefined,
  });
  return data;
}

export async function saveCodeLibraryItem(payload: {
  kind: CodeItemKind;
  problem_id?: number | null;
  title: string;
  language: CodingLanguageValue;
  code: string;
  tags?: string[];
}): Promise<CodeItemResponse> {
  const { data } = await apiClient.post<CodeItemResponse>("/coding/library", payload);
  return data;
}

export async function deleteCodeLibraryItem(itemId: number): Promise<MessageResponse> {
  const { data } = await apiClient.delete<MessageResponse>(`/coding/library/${itemId}`);
  return data;
}
