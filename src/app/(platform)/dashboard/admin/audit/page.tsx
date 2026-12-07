"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Download, ScrollText } from "lucide-react";
import { adminApi } from "@/lib/api/endpoints";
import type { AuditLog } from "@/lib/api/types";
import { DataTable, FiltersBar, PageHeader, Pagination, type AppliedFilter, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";
import { downloadCsv } from "../_lib/admin-ui";

const target = (l: AuditLog) => l.target ?? [l.entity, l.entity_id].filter(Boolean).join(" #");
const dateInput =
  "h-8 rounded-md border border-border-strong bg-surface px-2 text-sm text-ink focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15";

export default function AuditLogsPage() {
  const [filters, setFilters] = useState({ from: "", to: "", actor: "" });
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(50);
  const set = (patch: Partial<typeof filters>) => { setFilters((f) => ({ ...f, ...patch })); setPage(1); };
  const q = useQuery({
    queryKey: ["admin", "audit", filters, page, size],
    queryFn: () => adminApi.auditLogs({ from: filters.from || undefined, to: filters.to || undefined, actor: filters.actor || undefined, page, size }),
    placeholderData: keepPreviousData,
  });
  const columns: DataColumn<AuditLog>[] = [
    { key: "time", header: "Timestamp", mobile: "title", className: "tabular whitespace-nowrap", cell: (l) => formatDateTime(l.timestamp) },
    { key: "actor", header: "Actor", className: "tabular", cell: (l) => (l.actor_id != null ? `User #${l.actor_id}` : "System") },
    { key: "action", header: "Action", cell: (l) => <span className="font-medium text-ink">{humanize(l.action)}</span> },
    { key: "target", header: "Target", cell: (l) => target(l) || "—" },
    { key: "reason", header: "Reason", mobile: "hidden", cell: (l) => <span className="text-muted">{l.reason ?? "—"}</span> },
  ];
  const applied: AppliedFilter[] = [
    ...(filters.from ? [{ key: "from", label: "From", value: filters.from, onRemove: () => set({ from: "" }) }] : []),
    ...(filters.to ? [{ key: "to", label: "To", value: filters.to, onRemove: () => set({ to: "" }) }] : []),
    ...(filters.actor ? [{ key: "actor", label: "Actor", value: `#${filters.actor}`, onRemove: () => set({ actor: "" }) }] : []),
  ];
  const exportCsv = () => {
    const items = q.data?.items ?? [];
    downloadCsv(
      `audit-log-page-${page}.csv`,
      ["timestamp", "actor_id", "action", "target", "reason"],
      items.map((l) => [l.timestamp, l.actor_id, l.action, target(l), l.reason]),
    );
  };
  return (
    <>
      <PageHeader title="Audit logs" meta="Read-only record of profile edits, overrides, moderation and administrative actions (FR-12.1, BR-12)." />
      <DataTable
        caption="Audit log entries"
        columns={columns}
        rows={q.data?.items}
        rowKey={(l) => String(l.id)}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        density="compact"
        minWidth={760}
        empty={<EmptyState bordered={false} icon={ScrollText} title="No audit entries for these filters" description={applied.length ? "Widen the date range or clear the actor filter." : undefined} />}
        toolbar={
          <FiltersBar
            search={filters.actor}
            onSearchChange={(v) => set({ actor: v.replace(/\D/g, "") })}
            searchPlaceholder="Actor user ID"
            filters={
              <>
                <label className="inline-flex items-center gap-2 text-sm text-muted">
                  From
                  <input type="date" className={dateInput} value={filters.from} max={filters.to || undefined} onChange={(e) => set({ from: e.target.value })} />
                </label>
                <label className="inline-flex items-center gap-2 text-sm text-muted">
                  To
                  <input type="date" className={dateInput} value={filters.to} min={filters.from || undefined} onChange={(e) => set({ to: e.target.value })} />
                </label>
              </>
            }
            end={
              <Button variant="secondary" size="sm" icon={<Download className="size-4" aria-hidden />} onClick={exportCsv} disabled={!q.data?.items.length}>
                Export CSV
              </Button>
            }
            applied={applied}
            onClearAll={() => { setFilters({ from: "", to: "", actor: "" }); setPage(1); }}
            resultCount={q.data?.total ?? null}
            resultNoun="entries"
          />
        }
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} onSizeChange={(s) => { setSize(s); setPage(1); }} sizes={[25, 50, 100]} /> : undefined}
      />
    </>
  );
}
