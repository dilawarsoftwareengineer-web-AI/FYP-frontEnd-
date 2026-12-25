"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, onUnauthorized } from "@/lib/api/client";
import { authApi } from "@/lib/api/endpoints";
import { deviceKeys } from "@/lib/e2e";
import type { CurrentUser, Role } from "@/lib/api/types";

export type AuthStatus = "loading" | "authenticated" | "anonymous" | "error";

interface AuthContextValue {
  user: CurrentUser | null;
  status: AuthStatus;
  error: unknown;
  login: (email: string, password: string) => Promise<CurrentUser>;
  logout: () => Promise<void>;
  refresh: () => Promise<unknown>;
  hasRole: (...roles: Role[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
export const ME_KEY = ["auth", "me"] as const;

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const me = useQuery({
    queryKey: ME_KEY,
    queryFn: async () => {
      try {
        return await authApi.me();
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) return null;
        throw e;
      }
    },
    staleTime: 5 * 60_000,
    retry: 1,
  });

  useEffect(
    () =>
      onUnauthorized(() => {
        qc.setQueryData(ME_KEY, null);
      }),
    [qc],
  );

  const login = useCallback(
    async (email: string, password: string) => {
      await authApi.login(email, password);
      const user = await authApi.me();
      qc.setQueryData(ME_KEY, user);
      return user;
    },
    [qc],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      await deviceKeys.clear();
      qc.clear();
      qc.setQueryData(ME_KEY, null);
    }
  }, [qc]);

  const user = me.data ?? null;
  const status: AuthStatus = me.isPending
    ? "loading"
    : me.isError
      ? "error"
      : user
        ? "authenticated"
        : "anonymous";

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      status,
      error: me.error,
      login,
      logout,
      refresh: () => me.refetch(),
      hasRole: (...roles) => !!user && roles.includes(user.role),
    }),
    [user, status, me, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}

export function homeForRole(role: Role): string {
  return role === "admin" ? "/dashboard/admin" : role === "investor" ? "/dashboard/recommendations" : "/dashboard";
}
