"use client";

import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { adminApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { ModerationItem } from "@/lib/api/types";
import { PageHeader, Pagination, ReasonDialog, StatusBadge } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

const SIZE = 10;

export default function ModerationPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("pending");
  const [page, setPage] = useState(1);
  const [target, setTarget] = useState<{ item: ModerationItem; action: "approve" | "reject" } | null>(null);
  const q = useQuery({
    queryKey: ["admin", "moderation", status, page],
    queryFn: () => adminApi.moderation({ status: status || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const moderate = useMutation({
    mutationFn: ({ item, action, reason }: { item: ModerationItem; action: "approve" | "reject"; reason: string }) => adminApi.moderate(item.id, action, reason),
    onSuccess: (_d, v) => {
      toast.success(v.action === "approve" ? "Review approved and published." : "Review rejected.");
      setTarget(null);
      qc.invalidateQueries({ queryKey: ["admin", "moderation"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader
        title="Review Moderation"
        description="Approve or reject reviews and reports before they are published (FR-12.4)."
        actions={
          <div className="w-40">
            <Select aria-label="Status" placeholder="All" options={[{ value: "pending", label: "Pending" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }]} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} />
          </div>
        }
      />
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="Moderation queue is empty" />}>
        {(d) => (
          <>
            <ul className="space-y-3">
              {d.items.map((item) => (
                <li key={item.id}>
                  <Card>
                    <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div className="min-w-0">
                        <p className="text-sm font-medium">
                          {humanize(item.kind)}
                          {item.business_name ? ` for ${item.business_name}` : ""}
                          {typeof item.stars === "number" && <span className="tabular"> · {item.stars}/5</span>}
                        </p>
                        <p className="mt-1 whitespace-pre-wrap text-sm">{item.content}</p>
                        <p className="mt-1 text-xs text-muted">{item.author ?? "Unknown author"} · {formatDateTime(item.created_at)}</p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <StatusBadge status={item.status} />
                        {item.status === "pending" && (
                          <>
                            <Button size="sm" onClick={() => setTarget({ item, action: "approve" })}>Approve review</Button>
                            <Button size="sm" variant="danger" onClick={() => setTarget({ item, action: "reject" })}>Reject</Button>
                          </>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                </li>
              ))}
            </ul>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
      <ReasonDialog
        open={!!target}
        title={target?.action === "approve" ? "Approve review" : "Reject review"}
        confirmLabel={target?.action === "approve" ? "Approve review" : "Reject review"}
        destructive={target?.action === "reject"}
        loading={moderate.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && moderate.mutate({ ...target, reason })}
      />
    </>
  );
}
