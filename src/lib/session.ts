import type { QueryClient } from "@tanstack/react-query";
import type { CurrentUser } from "@/lib/api/types";

export const ME_KEY = ["auth", "me"] as const;
const CHANNEL = "vb.auth";

const identity = (u: CurrentUser | null | undefined) => (u ? `${u.user_id}:${u.role}` : "");

/**
 * Drop every cached response when the account on this screen changes. The identity query itself is
 * kept, so the components subscribed to it stay subscribed.
 */
export function switchIdentity(qc: QueryClient, next: CurrentUser | null): void {
  if (identity(qc.getQueryData<CurrentUser | null>(ME_KEY)) === identity(next)) return;
  qc.removeQueries({ predicate: (q) => q.queryKey[0] !== ME_KEY[0] });
  qc.getMutationCache().clear();
}

export function announceAuthChange(): void {
  if (typeof BroadcastChannel === "undefined") return;
  const channel = new BroadcastChannel(CHANNEL);
  channel.postMessage("changed");
  channel.close();
}

export function onAuthChange(fn: () => void): () => void {
  if (typeof BroadcastChannel === "undefined") return () => {};
  const channel = new BroadcastChannel(CHANNEL);
  channel.onmessage = fn;
  return () => channel.close();
}
