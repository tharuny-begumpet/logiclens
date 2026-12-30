import { apiClient } from "./client";
import type {
  AchievementCreatePayload,
  AchievementUpdatePayload,
  AdminMutationResult,
  PlatformOverview,
  ProblemCreatePayload,
  ProblemUpdatePayload,
  UserAdminItem,
  UserListResponse,
} from "../types/admin";
import type { UserRole } from "../types/auth";
import type { ProblemListItem, PaginatedProblemsResponse } from "../types/problems";

export async function getAdminOverview(): Promise<PlatformOverview> {
  const { data } = await apiClient.get<PlatformOverview>("/admin/overview");
  return data;
}

export async function listAdminUsers(search?: string): Promise<UserListResponse> {
  const { data } = await apiClient.get<UserListResponse>("/admin/users", {
    params: search ? { search } : undefined,
  });
  return data;
}

export async function updateUserRole(
  userId: number,
  role: UserRole
): Promise<UserAdminItem> {
  const { data } = await apiClient.patch<UserAdminItem>(
    `/admin/users/${userId}/role`,
    { role }
  );
  return data;
}

export async function createAdminProblem(
  payload: ProblemCreatePayload
): Promise<AdminMutationResult> {
  const { data } = await apiClient.post<AdminMutationResult>("/admin/problems", payload);
  return data;
}

export async function updateAdminProblem(
  problemId: number,
  payload: ProblemUpdatePayload
): Promise<AdminMutationResult> {
  const { data } = await apiClient.patch<AdminMutationResult>(
    `/admin/problems/${problemId}`,
    payload
  );
  return data;
}

export async function deleteAdminProblem(problemId: number): Promise<void> {
  await apiClient.delete(`/admin/problems/${problemId}`);
}

export async function listProblemsForAdmin(
  page = 1,
  pageSize = 50
): Promise<PaginatedProblemsResponse> {
  const { data } = await apiClient.get<PaginatedProblemsResponse>("/problems", {
    params: { page, page_size: pageSize },
  });
  return data;
}

export type { ProblemListItem };

export async function createAdminAchievement(
  payload: AchievementCreatePayload
): Promise<AdminMutationResult> {
  const { data } = await apiClient.post<AdminMutationResult>("/admin/achievements", payload);
  return data;
}

export async function updateAdminAchievement(
  achievementId: number,
  payload: AchievementUpdatePayload
): Promise<AdminMutationResult> {
  const { data } = await apiClient.patch<AdminMutationResult>(
    `/admin/achievements/${achievementId}`,
    payload
  );
  return data;
}
