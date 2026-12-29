"use client";

import { useEffect } from "react";
import { usePathname, useSearchParams } from "next/navigation";

const KEY = "vb:list-return";
const LABELS: Record<string, string> = {
  "/dashboard/recommendations": "Discovery Feed",
  "/dashboard/discover": "Discovery",
  "/dashboard/compare": "Compare",
};

/** Called by a list of businesses, so a business page can link back to it with its filters. */
export function useRememberList(userId: number | undefined) {
  const pathname = usePathname();
  const query = useSearchParams().toString();
  useEffect(() => {
    if (userId !== undefined && LABELS[pathname]) {
      sessionStorage.setItem(KEY, JSON.stringify({ userId, href: query ? `${pathname}?${query}` : pathname }));
    }
  }, [userId, pathname, query]);
}

/** The list this account last looked at in this tab, or null. */
export function lastList(userId: number | undefined): { label: string; href: string } | null {
  if (typeof window === "undefined") return null;
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) ?? "null");
    const label = saved && saved.userId === userId ? LABELS[String(saved.href).split("?")[0]] : undefined;
    return label ? { label, href: saved.href } : null;
  } catch {
    return null;
  }
}
