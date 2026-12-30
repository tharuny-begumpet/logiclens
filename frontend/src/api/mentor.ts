import { apiClient } from "./client";
import type {
  StudentDetailResponse,
  StudentListResponse,
} from "../types/mentor";

export async function listStudents(search?: string): Promise<StudentListResponse> {
  const { data } = await apiClient.get<StudentListResponse>("/mentor/students", {
    params: search ? { search } : undefined,
  });
  return data;
}

export async function getStudentDetail(
  studentId: number
): Promise<StudentDetailResponse> {
  const { data } = await apiClient.get<StudentDetailResponse>(
    `/mentor/students/${studentId}`
  );
  return data;
}
