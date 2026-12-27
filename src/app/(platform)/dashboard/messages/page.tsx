"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Lock } from "lucide-react";
import { messagingApi, toPage } from "@/lib/api/endpoints";
import { PageHeader } from "@/components/shared/misc";
import { IntroductionsPanel } from "@/components/business/introductions";
import { EmptyState, QueryState } from "@/components/shared/states";
import { formatRelativeTime, getInitials, truncate } from "@/lib/utils";

export default function MessagesPage() {
  const q = useQuery({
    queryKey: ["conversations"],
    queryFn: async () => toPage(await messagingApi.conversations(), 1, 100),
    refetchInterval: 30_000,
  });
  return (
    <>
      <PageHeader title="Messages" description="Conversations with matched investors and businesses. Messages are end-to-end encrypted: only you and the other person can read them." />
      <IntroductionsPanel />
      <QueryState
        query={q}
        isEmpty={(d) => d.items.length === 0}
        empty={<EmptyState title="No conversations yet" description="Conversations start from a business page or a recommendation once you are matched." />}
      >
        {(d) => (
          <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
            {d.items.map((c) => (
              <li key={c.conv_id}>
                <Link href={`/dashboard/messages/${c.conv_id}`} className="flex items-center gap-3 px-4 py-3 hover:bg-page">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-navy text-xs font-medium text-white">
                    {getInitials(c.counterpart_name)}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center justify-between gap-2">
                      <span className={`truncate ${c.unread_count ? "font-semibold" : "font-medium"}`}>{c.counterpart_name ?? `Conversation #${c.conv_id}`}</span>
                      <span className="shrink-0 text-xs text-muted">{formatRelativeTime(c.last_message_at ?? c.created_at)}</span>
                    </span>
                    <span className="flex items-center justify-between gap-2 text-sm text-muted">
                      <span className="truncate">{c.last_message ? truncate(c.last_message, 80) : "No messages yet"}</span>
                      {!!c.unread_count && (
                        <span className="tabular rounded-full bg-primary px-2 text-xs font-semibold text-on-primary" aria-label={`${c.unread_count} unread`}>
                          {c.unread_count}
                        </span>
                      )}
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </QueryState>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted"><Lock className="h-3.5 w-3.5" aria-hidden /> Only conversation participants can read messages.</p>
    </>
  );
}
