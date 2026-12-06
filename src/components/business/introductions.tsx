"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { messagingApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { StatusBadge } from "@/components/shared/misc";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils";

/** Introduction requests (the second match path besides recommendations). */
export function IntroductionsPanel() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["introductions"], queryFn: () => messagingApi.introductions() });
  const respond = useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: "accept" | "decline" }) => messagingApi.respondIntroduction(id, decision),
    onSuccess: (_d, v) => {
      toast.success(v.decision === "accept" ? "Introduction accepted. The investor can now message you." : "Introduction declined.");
      qc.invalidateQueries({ queryKey: ["introductions"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (!q.data || q.data.items.length === 0) return null;
  const isBusiness = user?.role === "business";
  return (
    <Card className="mb-6">
      <CardHeader title="Introduction requests" description={isBusiness ? "Investors who asked to connect with you." : "Requests you have sent to businesses."} />
      <CardContent className="py-0">
        <ul className="divide-y divide-border">
          {q.data.items.map((i) => (
            <li key={i.id} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <p className="text-sm font-medium">{isBusiness ? i.investor_name ?? "Investor" : i.business_name ?? "Business"}</p>
                {i.note && <p className="text-sm text-muted">{i.note}</p>}
                <p className="text-xs text-muted">{formatRelativeTime(i.created_at)}</p>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={i.status} />
                {isBusiness && i.status === "pending" && (
                  <>
                    <Button size="sm" loading={respond.isPending && respond.variables?.id === i.id && respond.variables.decision === "accept"} onClick={() => respond.mutate({ id: i.id, decision: "accept" })}>Accept</Button>
                    <Button size="sm" variant="secondary" loading={respond.isPending && respond.variables?.id === i.id && respond.variables.decision === "decline"} onClick={() => respond.mutate({ id: i.id, decision: "decline" })}>Decline</Button>
                  </>
                )}
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
