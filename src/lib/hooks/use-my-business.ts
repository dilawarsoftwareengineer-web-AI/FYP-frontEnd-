"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/client";
import { businessApi } from "@/lib/api/endpoints";
import { useAuth } from "@/providers/auth-provider";

export const MY_BUSINESS_KEY = ["business", "me"] as const;

/** Current user's business profile; resolves to null when not yet created (404). */
export function useMyBusiness() {
  const { user } = useAuth();
  return useQuery({
    queryKey: MY_BUSINESS_KEY,
    enabled: user?.role === "business",
    queryFn: async () => {
      try {
        return await businessApi.me();
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }
    },
  });
}
