import { apiClient } from "./client";
import type {
  RecommendationResponse,
  RevisionQueueResponse,
  RoadmapResponse,
} from "../types/problems";

export async function getRoadmap(): Promise<RoadmapResponse> {
  const { data } = await apiClient.get<RoadmapResponse>("/roadmap");
  return data;
}

export async function getRecommendations(): Promise<RecommendationResponse> {
  const { data } = await apiClient.get<RecommendationResponse>("/recommendations");
  return data;
}

export async function getRevisionQueue(): Promise<RevisionQueueResponse> {
  const { data } = await apiClient.get<RevisionQueueResponse>("/revision");
  return data;
}
