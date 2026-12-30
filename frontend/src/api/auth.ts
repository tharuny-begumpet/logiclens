import { apiClient } from "./client";
import type {
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  TokenResponse,
} from "../types/auth";

export async function registerUser(payload: RegisterPayload): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/register", payload);
  return data;
}

export async function loginUser(payload: LoginPayload): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
  return data;
}

export async function refreshAuthToken(refreshToken: string): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>("/auth/refresh", {
    refresh_token: refreshToken,
  });
  return data;
}

export async function logoutUser(refreshToken: string): Promise<MessageResponse> {
  const { data } = await apiClient.post<MessageResponse>("/auth/logout", {
    refresh_token: refreshToken,
  });
  return data;
}

export async function requestPasswordReset(email: string): Promise<MessageResponse> {
  const { data } = await apiClient.post<MessageResponse>("/auth/forgot-password", { email });
  return data;
}

export async function confirmPasswordReset(
  token: string,
  newPassword: string
): Promise<MessageResponse> {
  const { data } = await apiClient.post<MessageResponse>("/auth/reset-password", {
    token,
    new_password: newPassword,
  });
  return data;
}
