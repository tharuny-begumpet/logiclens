import { apiClient } from "./client";
import type {
  JournalCreatePayload,
  JournalEntryItem,
  JournalListResponse,
  JournalUpdatePayload,
} from "../types/reflections";
import type { MessageResponse } from "../types/auth";

export async function createJournalEntry(payload: JournalCreatePayload): Promise<JournalEntryItem> {
  const { data } = await apiClient.post<JournalEntryItem>("/journal", payload);
  return data;
}

export async function listJournalEntries(params?: {
  topic?: string;
  pattern?: string;
  search?: string;
}): Promise<JournalListResponse> {
  const { data } = await apiClient.get<JournalListResponse>("/journal", { params });
  return data;
}

export async function updateJournalEntry(
  entryId: number,
  payload: JournalUpdatePayload
): Promise<JournalEntryItem> {
  const { data } = await apiClient.patch<JournalEntryItem>(`/journal/${entryId}`, payload);
  return data;
}

export async function deleteJournalEntry(entryId: number): Promise<MessageResponse> {
  const { data } = await apiClient.delete<MessageResponse>(`/journal/${entryId}`);
  return data;
}
