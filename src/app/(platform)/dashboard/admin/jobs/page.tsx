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
import { formatDateTime, humanize } from "@/lib/utils";

const STATUSES = [
  { value: "failed", label: "Failed" },
  { value: "", label: "All statuses" },
  { value: "queued", label: "Queued" },
  { value: "running", label: "Running" },
  { value: "succeeded", label: "Succeeded" },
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
  });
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
    { key: "id", header: "Job", mobile: "title", cell: (j) => <span className="font-medium text-ink">#{j.id} {humanize(j.kind)}</span> },
    { key: "status", header: "Status", mobile: "status", cell: (j) => <StatusBadge dot status={j.status} /> },
    { key: "business", header: "Business", numeric: true, cell: (j) => (j.business_id == null ? "—" : `#${j.business_id}`) },
    { key: "attempts", header: "Attempts", numeric: true, cell: (j) => `${j.attempts}/${j.max_attempts}` },
    { key: "error", header: "Last error", cell: (j) => <span className="text-muted">{j.last_error ?? "—"}</span> },
    { key: "updated", header: "Updated", numeric: true, className: "whitespace-nowrap", cell: (j) => formatDateTime(j.updated_at) },
  ];
  return (
    <>
      <PageHeader
        title="Background jobs"
        meta={counts ? Object.entries(counts).map(([k, v]) => `${humanize(k)}: ${v}`).join(" · ") : "Report generation jobs and their failures."}
        actions={<CompactSelect label="Status" value={status} onChange={(v) => { setStatus(v); setPage(1); }} options={STATUSES} />}
      />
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
