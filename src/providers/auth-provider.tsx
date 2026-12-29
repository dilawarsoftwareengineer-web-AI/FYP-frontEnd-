"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from "react";
import { clearDrafts } from "@/lib/drafts";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, onUnauthorized, resetCsrfCache } from "@/lib/api/client";
import { authApi } from "@/lib/api/endpoints";
import { deviceKeys } from "@/lib/e2e";
import { announceAuthChange, ME_KEY, onAuthChange, switchIdentity } from "@/lib/session";
import { canAccess } from "@/lib/navigation";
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
export { ME_KEY };

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const me = useQuery({
    queryKey: ME_KEY,
    queryFn: async () => {
      let next: CurrentUser | null;
      try {
        next = await authApi.me();
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 401)) throw e;
        next = null;
      }
      // A different account than the one on screen: drop its data before anything renders it.
      switchIdentity(qc, next);
      return next;
    },
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: "always",
    retry: 1,
  });

  useEffect(
    () =>
      onUnauthorized(() => {
        switchIdentity(qc, null);
        qc.setQueryData(ME_KEY, null);
      }),
    [qc],
  );

  // Another tab signed in or out. The cookie is shared, so show a neutral state and ask who we are now.
  useEffect(
    () =>
      onAuthChange(() => {
        resetCsrfCache();
        void qc.resetQueries({ queryKey: ME_KEY });
      }),
    [qc],
  );

  const login = useCallback(
    async (email: string, password: string) => {
      await authApi.login(email, password);
      // A slow identity request started before this sign-in must not overwrite it.
      await qc.cancelQueries();
      resetCsrfCache();
      const user = await authApi.me();
      switchIdentity(qc, user);
      qc.setQueryData(ME_KEY, user);
      announceAuthChange();
      return user;
    },
    [qc],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      await deviceKeys.clear();
      clearDrafts();
      await qc.cancelQueries();
      resetCsrfCache();
      // Never qc.clear(): it detaches the identity query and the header keeps the old account.
      switchIdentity(qc, null);
      qc.setQueryData(ME_KEY, null);
      announceAuthChange();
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

/** Where to go after sign-in: the requested page only if this role may open it. */
export function landingPath(role: Role, next: string | null): string {
  if (!next || !next.startsWith("/dashboard")) return homeForRole(role);
  const path = next.split(/[?#]/)[0];
  return path === "/dashboard" || !canAccess(role, path) ? homeForRole(role) : next;
}
