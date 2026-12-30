const ACCESS_TOKEN_KEY = "logiclens_access_token";
const REFRESH_TOKEN_KEY = "logiclens_refresh_token";

type AuthClearedListener = () => void;

let onAuthCleared: AuthClearedListener | null = null;

export function setOnAuthCleared(listener: AuthClearedListener | null): void {
  onAuthCleared = listener;
}

export function getAccessToken(): string | null {
  return window.localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  return window.localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setTokens(accessToken: string, refreshToken: string): void {
  window.localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  window.localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearTokens(notify = false): void {
  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
  if (notify && onAuthCleared) {
    onAuthCleared();
  }
}
