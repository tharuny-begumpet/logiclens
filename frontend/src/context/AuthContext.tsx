import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { loginUser, logoutUser, registerUser } from "../api/auth";
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  setOnAuthCleared,
  setTokens,
} from "../api/tokenStorage";
import { getMyProfile } from "../api/users";
import type { LoginPayload, RegisterPayload, UserProfile, UserRole } from "../types/auth";

interface AuthContextValue {
  user: UserProfile | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (payload: LoginPayload) => Promise<UserProfile>;
  register: (payload: RegisterPayload) => Promise<UserProfile>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<UserProfile>;
  setUser: (user: UserProfile) => void;
  hasRole: (...roles: UserRole[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    setOnAuthCleared(() => {
      setUser(null);
    });
    return () => {
      setOnAuthCleared(null);
    };
  }, []);

  useEffect(() => {
    let active = true;

    async function hydrateSession() {
      const hasAnyToken = Boolean(getAccessToken() || getRefreshToken());
      if (!hasAnyToken) {
        if (active) setIsLoading(false);
        return;
      }
      try {
        const profile = await getMyProfile();
        if (active) setUser(profile);
      } catch {
        clearTokens(false);
        if (active) setUser(null);
      } finally {
        if (active) setIsLoading(false);
      }
    }

    void hydrateSession();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (payload: LoginPayload): Promise<UserProfile> => {
    const data = await loginUser(payload);
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload: RegisterPayload): Promise<UserProfile> => {
    const data = await registerUser(payload);
    setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async (): Promise<void> => {
    const refreshToken = getRefreshToken();
    try {
      if (refreshToken) {
        await logoutUser(refreshToken);
      }
    } catch {
      // Clear local session even if server call fails.
    } finally {
      clearTokens(false);
      setUser(null);
    }
  }, []);

  const refreshUser = useCallback(async (): Promise<UserProfile> => {
    const profile = await getMyProfile();
    setUser(profile);
    return profile;
  }, []);

  const hasRole = useCallback(
    (...roles: UserRole[]) => {
      if (!user) return false;
      return roles.includes(user.role);
    },
    [user]
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isLoading,
      login,
      register,
      logout,
      refreshUser,
      setUser,
      hasRole,
    }),
    [user, isLoading, login, register, logout, refreshUser, hasRole]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return ctx;
}
