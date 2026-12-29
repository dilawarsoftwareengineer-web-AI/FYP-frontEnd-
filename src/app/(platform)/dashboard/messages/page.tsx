"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Lock } from "lucide-react";
import { messagingApi, toPage } from "@/lib/api/endpoints";
import { PageHeader } from "@/components/shared/misc";
import { IntroductionsPanel } from "@/components/business/introductions";
import { EmptyState, QueryState } from "@/components/shared/states";
import { ConversationItems } from "@/components/messaging/conversation-list";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function MessagesPage() {
  const q = useQuery({
    queryKey: ["conversations"],
    queryFn: async () => toPage(await messagingApi.conversations(), 1, 100),
    refetchInterval: 30_000,
  });
  const [search, setSearch] = useState("");
  const needle = search.trim().toLowerCase();
  return (
    <>
      <PageHeader title="Messages" description="Conversations with matched investors and businesses. Messages are end-to-end encrypted: only you and the other person can read them." />
      <IntroductionsPanel />
      <QueryState
        query={q}
        isEmpty={(d) => d.items.length === 0}
        empty={<EmptyState title="No conversations yet" description="Conversations start from a business page or a recommendation once you are matched." />}
      >
        {(d) => {
          // Names only: message text is encrypted and never searched on the server.
          const found = d.items.filter((c) => (c.counterpart_name ?? "").toLowerCase().includes(needle));
          return (
            <div className="space-y-3">
              <Input label="Search conversations" type="search" value={search} placeholder="Name" onChange={(e) => setSearch(e.target.value)} />
              <Card>
                {found.length ? <ConversationItems items={found} emptyPreview="No messages yet" /> : <p className="p-4 text-sm text-muted">No conversation with that name.</p>}
              </Card>
            </div>
          );
        }}
      </QueryState>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted"><Lock className="h-3.5 w-3.5" aria-hidden /> Only conversation participants can read messages.</p>
    </>
  );
}
