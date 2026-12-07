"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { MessageSquareText } from "lucide-react";
import { adminApi, adminBatchApi, batchSummary } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { ModerationItem } from "@/lib/api/types";
import { PageHeader, Pagination, ReasonDialog, StatusBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/states";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { cn, formatDateTime, humanize } from "@/lib/utils";

type StatusTab = "pending" | "approved" | "rejected" | "all";
type Action = "approve" | "reject";

const title = (i: ModerationItem) => `${humanize(i.kind)}${i.business_name ? ` for ${i.business_name}` : ""}`;

export default function ModerationPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState<StatusTab>("pending");
  const [page, setPage] = useState(1);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [target, setTarget] = useState<{ item: ModerationItem; action: Action } | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [batch, setBatch] = useState<Action | null>(null);
  const q = useQuery({
    queryKey: ["admin", "moderation", status === "all" ? "" : status, page],
    queryFn: () => adminApi.moderation({ status: status === "all" ? undefined : status, page, size: 10 }),
    placeholderData: keepPreviousData,
  });
  const moderate = useMutation({
    mutationFn: ({ item, action, reason }: { item: ModerationItem; action: Action; reason: string }) => adminApi.moderate(item.id, action, reason),
    onSuccess: (_d, v) => {
      toast.success(v.action === "approve" ? "Review approved and published." : "Review rejected.");
      setTarget(null);
      setActiveId(null);
      qc.invalidateQueries({ queryKey: ["admin", "moderation"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const batchModerate = useMutation({
    mutationFn: ({ action, reason }: { action: Action; reason: string }) => adminBatchApi.moderation(selected, action, reason),
    onSuccess: (r) => {
      (r.failed.length ? toast.warning : toast.success)(batchSummary(r, "review"));
      setBatch(null);
      setSelected([]);
      setActiveId(null);
      qc.invalidateQueries({ queryKey: ["admin", "moderation"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const items = q.data?.items ?? [];
  const toggleSel = (id: number) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const active = items.find((i) => i.id === activeId) ?? items[0] ?? null;

  const actions = (item: ModerationItem) =>
    item.status === "pending" ? (
      <div className="flex flex-wrap justify-end gap-2">
        <Button variant="danger" onClick={() => setTarget({ item, action: "reject" })}>Reject</Button>
        <Button onClick={() => setTarget({ item, action: "approve" })}>Approve review</Button>
      </div>
    ) : null;

  return (
    <>
      <PageHeader
        title="Review moderation"
        meta="Approve or reject reviews and reports before they are published (FR-12.4)."
        tabs={
          <Tabs<StatusTab>
            label="Moderation status"
            idBase="moderation-status"
            value={status}
            onChange={(v) => { setStatus(v); setPage(1); setActiveId(null); setSelected([]); }}
            items={[
              { value: "pending", label: "Pending", count: status === "pending" ? q.data?.total : undefined },
              { value: "approved", label: "Approved" },
              { value: "rejected", label: "Rejected" },
              { value: "all", label: "All" },
            ]}
          />
        }
      />
      {q.isPending ? (
        <LoadingBlock rows={4} label="Loading moderation queue" />
      ) : q.isError ? (
        <ErrorState error={q.error} title="Could not load the moderation queue" onRetry={() => q.refetch()} />
      ) : items.length === 0 ? (
        <EmptyState icon={MessageSquareText} title={status === "pending" ? "Moderation queue is empty" : "No items"} description={status === "pending" ? "New reviews and reports appear here before they are published." : undefined} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <Card as="section" aria-labelledby="mod-queue">
            <h2 id="mod-queue" className="sr-only">Queue</h2>
            {selected.length > 0 && (
              <div className="flex min-h-12 flex-wrap items-center gap-2 border-b border-border bg-primary-subtle px-4 py-2 text-sm">
                <span className="tabular font-medium text-ink">{selected.length} selected</span>
                <Button size="sm" onClick={() => setBatch("approve")}>Approve selected</Button>
                <Button size="sm" variant="danger" onClick={() => setBatch("reject")}>Reject selected</Button>
                <Button size="sm" variant="ghost" className="ml-auto" onClick={() => setSelected([])}>Clear selection</Button>
              </div>
            )}
            <ul className="divide-y divide-border">
              {items.map((item) => {
                const on = active?.id === item.id;
                return (
                  <li key={item.id} className="flex flex-wrap">
                    {item.status === "pending" && (
                      <label className="flex items-start py-3 pl-4">
                        <span className="sr-only">Select {title(item)}</span>
                        <input type="checkbox" className="mt-1 size-4 accent-[var(--color-primary)]" checked={selected.includes(item.id)} onChange={() => toggleSel(item.id)} />
                      </label>
                    )}
                    <button
                      type="button"
                      aria-current={on ? "true" : undefined}
                      onClick={() => setActiveId(item.id)}
                      className={cn(
                        "flex min-w-0 flex-1 items-start justify-between gap-3 px-4 py-3 text-left hover:bg-hover focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-primary/30",
                        on && "bg-primary-subtle shadow-[inset_2px_0_0_var(--color-primary)]",
                      )}
                    >
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium text-ink">{title(item)}</span>
                        <span className="mt-0.5 block truncate text-sm text-muted">{item.content}</span>
                        <span className="tabular mt-0.5 block text-xs text-muted">{formatDateTime(item.created_at)}</span>
                      </span>
                      <StatusBadge dot status={item.status} />
                    </button>
                    {/* On narrow screens the preview sits inline under the active item. */}
                    {on && (
                      <div className="w-full space-y-3 border-t border-border p-4 lg:hidden">
                        <p className="whitespace-pre-wrap text-sm text-ink">{item.content}</p>
                        <p className="text-xs text-muted">{item.author ?? "Unknown author"}{typeof item.stars === "number" ? ` · ${item.stars} out of 5` : ""}</p>
                        {actions(item)}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
            {q.data && <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={(p) => { setPage(p); setActiveId(null); }} />}
          </Card>
          {active && (
            <Card as="section" aria-labelledby="mod-preview" className="hidden lg:block lg:self-start">
              <CardHeader titleId="mod-preview" title={title(active)} description={`${active.author ?? "Unknown author"} · ${formatDateTime(active.created_at)}`} actions={<StatusBadge status={active.status} />} />
              <CardContent className="space-y-3">
                {typeof active.stars === "number" && <p className="tabular text-sm text-ink-2">Rating: {active.stars} out of 5</p>}
                <p className="whitespace-pre-wrap text-sm text-ink">{active.content}</p>
                {active.business_id && (
                  <Link href={`/dashboard/businesses/${active.business_id}`} className="text-sm text-primary hover:underline">View business profile</Link>
                )}
              </CardContent>
              {actions(active) && <CardFooter>{actions(active)}</CardFooter>}
            </Card>
          )}
        </div>
      )}
      <ReasonDialog
        open={!!target}
        title={target?.action === "approve" ? "Approve review" : "Reject review"}
        confirmLabel={target?.action === "approve" ? "Approve review" : "Reject review"}
        destructive={target?.action === "reject"}
        loading={moderate.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && moderate.mutate({ ...target, reason })}
      />
      <ReasonDialog
        open={!!batch}
        title={batch ? `${batch === "approve" ? "Approve" : "Reject"} ${selected.length} review${selected.length === 1 ? "" : "s"}` : ""}
        description="Each review is moderated and audited separately with this reason."
        confirmLabel={batch === "approve" ? "Approve selected" : "Reject selected"}
        destructive={batch === "reject"}
        loading={batchModerate.isPending}
        onClose={() => setBatch(null)}
        onConfirm={(reason) => batch && batchModerate.mutate({ action: batch, reason })}
      />
    </>
  );
}
