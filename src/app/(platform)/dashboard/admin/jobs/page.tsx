"use client";

import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ListChecks } from "lucide-react";
import { adminExtraApi, type AdminJob } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { CompactSelect, DataTable, PageHeader, Pagination, StatusBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { JOB_KIND_LABEL, JOB_STATUS_LABEL } from "@/components/business/background-activity";
import { formatDateTime, humanize } from "@/lib/utils";

const STATUSES = [
  { value: "failed", label: "Failed" },
  { value: "", label: "All statuses" },
  { value: "queued", label: "Pending" },
  { value: "running", label: "Processing" },
  { value: "succeeded", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
];

export default function AdminJobsPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("failed");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);
  const q = useQuery({
    queryKey: ["admin", "jobs", status, page, size],
    queryFn: () => adminExtraApi.jobs({ status: status || undefined, limit: size, offset: (page - 1) * size }),
    placeholderData: keepPreviousData,
    refetchInterval: 10_000,
  });
  const run = useMutation({
    mutationFn: (kind: string) => adminExtraApi.runJob(kind),
    onSuccess: (j) => {
      toast.success(`Job #${j.id} queued.`);
      qc.invalidateQueries({ queryKey: ["admin", "jobs"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const alive = q.data?.workers?.filter((w) => w.alive) ?? [];
  const retry = useMutation({
    mutationFn: (id: number) => adminExtraApi.retryJob(id),
    onSuccess: (j) => {
      toast.success(`Job re-queued as #${j.id}.`);
      qc.invalidateQueries({ queryKey: ["admin", "jobs"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const counts = q.data?.counts;
  const columns: DataColumn<AdminJob>[] = [
    { key: "id", header: "Job", mobile: "title", cell: (j) => <span className="font-medium text-ink">#{j.id} {JOB_KIND_LABEL[j.kind] ?? humanize(j.kind)}</span> },
    { key: "status", header: "Status", mobile: "status", cell: (j) => <StatusBadge dot status={j.status} label={JOB_STATUS_LABEL[j.status]} /> },
    { key: "business", header: "Business", numeric: true, cell: (j) => (j.business_id == null ? "—" : `#${j.business_id}`) },
    { key: "attempts", header: "Attempts", numeric: true, cell: (j) => `${j.attempts}/${j.max_attempts}` },
    { key: "error", header: "Last error", cell: (j) => <span className="text-muted">{j.last_error ?? "—"}</span> },
    { key: "updated", header: "Updated", numeric: true, className: "whitespace-nowrap", cell: (j) => formatDateTime(j.updated_at) },
  ];
  return (
    <>
      <PageHeader
        title="Background jobs"
        meta={counts ? Object.entries(counts).map(([k, v]) => `${JOB_STATUS_LABEL[k] ?? humanize(k)}: ${v}`).join(" · ") : "Background work and its failures."}
        actions={<CompactSelect label="Status" value={status} onChange={(v) => { setStatus(v); setPage(1); }} options={STATUSES} />}
      />
      <section className="mb-4 rounded-lg border border-border bg-surface p-4" aria-label="Workers and scheduled jobs">
        <p className="text-sm text-ink" role="status">
          {q.isPending ? "Checking workers..." : alive.length > 0
            ? `${alive.length} worker(s) running (${alive.map((w) => w.mode).join(", ")}), ${alive.reduce((n, w) => n + w.processed, 0)} job(s) processed since start.`
            : "No worker has reported in recently. Queued jobs will wait until one starts."}
        </p>
        {!!q.data?.schedule?.length && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <span className="text-sm text-muted">Run now:</span>
            {q.data.schedule.map((s) => (
              <Button key={s.kind} size="sm" variant="secondary" loading={run.isPending && run.variables === s.kind} onClick={() => run.mutate(s.kind)}>
                {JOB_KIND_LABEL[s.kind] ?? humanize(s.kind)}
              </Button>
            ))}
          </div>
        )}
      </section>
      <DataTable
        caption="Background jobs"
        columns={columns}
        rows={q.data?.items ?? []}
        rowKey={(j) => j.id}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        minWidth={720}
        empty={<EmptyState bordered={false} icon={ListChecks} title={status === "failed" ? "No failed jobs" : "No jobs"} />}
        rowActions={(j) =>
          j.status === "failed" || j.status === "cancelled" ? (
            <Button size="sm" variant="secondary" loading={retry.isPending && retry.variables === j.id} onClick={() => retry.mutate(j.id)}>Retry</Button>
          ) : null
        }
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={page} size={size} total={q.data.total} onPage={setPage} onSizeChange={(s) => { setSize(s); setPage(1); }} /> : undefined}
      />
    </>
  );
}
