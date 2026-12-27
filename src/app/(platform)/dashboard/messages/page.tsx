"use client";

import { useQuery } from "@tanstack/react-query";
import { Lock } from "lucide-react";
import { messagingApi, toPage } from "@/lib/api/endpoints";
import { PageHeader } from "@/components/shared/misc";
import { IntroductionsPanel } from "@/components/business/introductions";
import { EmptyState, QueryState } from "@/components/shared/states";
import { ConversationItems } from "@/components/messaging/conversation-list";
import { Card } from "@/components/ui/card";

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
          <Card>
            <ConversationItems items={d.items} emptyPreview="No messages yet" />
          </Card>
        )}
      </QueryState>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted"><Lock className="h-3.5 w-3.5" aria-hidden /> Only conversation participants can read messages.</p>
    </>
  );
}
