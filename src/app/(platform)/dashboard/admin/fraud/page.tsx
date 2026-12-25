"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ShieldCheck } from "lucide-react";
import { adminApi, adminBatchApi, batchSummary } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { FraudAlert } from "@/lib/api/types";
import { DataTable, PageHeader, Pagination, ReasonDialog, StatusBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { Tabs } from "@/components/ui/tabs";
import { Dialog } from "@/components/ui/dialog";
import { Button, buttonClasses } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";
import { severityRank } from "../_lib/admin-ui";

type StatusTab = "open" | "confirmed" | "dismissed" | "all";
type Decision = "dismissed" | "confirmed";

export default function FraudAlertsPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState<StatusTab>("open");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);
  const [detail, setDetail] = useState<FraudAlert | null>(null);
  const [target, setTarget] = useState<{ a: FraudAlert; next: Decision } | null>(null);
  const [selected, setSelected] = useState<(string | number)[]>([]);
  const [batch, setBatch] = useState<Decision | null>(null);
  const q = useQuery({
    queryKey: ["admin", "alerts", status === "all" ? "" : status, page, size],
    queryFn: () => adminApi.alerts({ status: status === "all" ? undefined : status, page, size }),
    placeholderData: keepPreviousData,
  });
  const update = useMutation({
    mutationFn: ({ a, next, reason }: { a: FraudAlert; next: Decision; reason: string }) => adminApi.updateAlert(a.alert_id, next, reason),
    onSuccess: (_d, v) => {
      toast.success(v.next === "confirmed" ? "Alert confirmed as fraud." : "Alert dismissed.");
      setTarget(null);
      setDetail(null);
      qc.invalidateQueries({ queryKey: ["admin", "alerts"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const batchUpdate = useMutation({
    mutationFn: ({ next, reason }: { next: Decision; reason: string }) => adminBatchApi.alerts(selected.map(Number), next, reason),
    onSuccess: (r) => {
      (r.failed.length ? toast.warning : toast.success)(batchSummary(r, "alert"));
      setBatch(null);
      setSelected([]);
      qc.invalidateQueries({ queryKey: ["admin", "alerts"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  // Highest severity first, then newest, within the loaded page.
  const rows = useMemo(
    () => [...(q.data?.items ?? [])].sort((a, b) => severityRank(a.severity) - severityRank(b.severity) || b.created_at.localeCompare(a.created_at)),
    [q.data],
  );
  const columns: DataColumn<FraudAlert>[] = [
    { key: "severity", header: "Severity", mobile: "status", cell: (a) => <StatusBadge status={a.severity} label={humanize(a.severity)} /> },
    { key: "type", header: "Type", mobile: "title", cell: (a) => <span className="font-medium text-ink">{humanize(a.type)}</span> },
    { key: "description", header: "Description", cell: (a) => <span className="line-clamp-2 max-w-md">{a.description}</span> },
    { key: "status", header: "Status", cell: (a) => <StatusBadge dot status={a.status} /> },
    { key: "raised", header: "Raised", numeric: true, className: "whitespace-nowrap", cell: (a) => formatDateTime(a.created_at) },
  ];
  return (
    <>
      <PageHeader
        title="Fraud alerts"
        meta="Raised automatically when verification documents do not match, or reported financial figures deviate strongly from sector statistics (FR-12.3)."
        tabs={
          <Tabs<StatusTab>
            label="Alert status"
            idBase="fraud-status"
            value={status}
            onChange={(v) => { setStatus(v); setPage(1); setSelected([]); }}
            items={[
              { value: "open", label: "Open", count: status === "open" ? q.data?.total : undefined },
              { value: "confirmed", label: "Confirmed" },
              { value: "dismissed", label: "Dismissed" },
              { value: "all", label: "All" },
            ]}
          />
        }
      />
      <DataTable
        caption="Fraud alerts, highest severity first"
        columns={columns}
        rows={rows}
        rowKey={(a) => a.alert_id}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        minWidth={820}
        onRowClick={setDetail}
        selectable={status === "open"}
        selected={selected}
        onSelectedChange={setSelected}
        rowLabel={(a) => `alert #${a.alert_id}`}
        batchActions={
          <>
            <Button size="sm" variant="secondary" onClick={() => setBatch("dismissed")}>Dismiss selected</Button>
            <Button size="sm" variant="destructive" onClick={() => setBatch("confirmed")}>Confirm selected</Button>
          </>
        }
        empty={<EmptyState bordered={false} icon={ShieldCheck} title={status === "open" ? "No open alerts" : "No alerts"} description={status === "open" ? "New alerts appear here when the anomaly checks flag a business." : undefined} />}
        rowActions={(a) => (
          <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); setDetail(a); }} aria-label={`Open alert ${humanize(a.type)}`}>
            {a.status === "open" ? "Review" : "View"}
          </Button>
        )}
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} onSizeChange={(s) => { setSize(s); setPage(1); }} /> : undefined}
      />
      <Dialog
        open={!!detail && !target}
        onClose={() => setDetail(null)}
        size="form"
        title={detail ? humanize(detail.type) : ""}
        description={detail ? `Raised ${formatDateTime(detail.created_at)}` : undefined}
        footer={
          detail && (
            <>
              <Button variant="secondary" onClick={() => setDetail(null)} data-autofocus>Close</Button>
              {detail.status === "open" && (
                <>
                  <Button variant="secondary" onClick={() => setTarget({ a: detail, next: "dismissed" })}>Dismiss</Button>
                  <Button variant="destructive" onClick={() => setTarget({ a: detail, next: "confirmed" })}>Confirm fraud</Button>
                </>
              )}
            </>
          )
        }
      >
        {detail && (
          <div className="space-y-4 text-sm">
            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              <div><dt className="text-muted">Severity</dt><dd className="mt-1"><StatusBadge status={detail.severity} label={humanize(detail.severity)} /></dd></div>
              <div><dt className="text-muted">Status</dt><dd className="mt-1"><StatusBadge status={detail.status} /></dd></div>
              <div><dt className="text-muted">Alert ID</dt><dd className="tabular mt-1 text-ink">#{detail.alert_id}</dd></div>
            </dl>
            <div>
              <h3 className="font-medium text-ink">Signal</h3>
              <p className="mt-1 whitespace-pre-wrap text-ink-2">{detail.description}</p>
            </div>
            {detail.resolution_reason && (
              <div>
                <h3 className="font-medium text-ink">Resolution note</h3>
                <p className="mt-1 text-ink-2">{detail.resolution_reason}</p>
              </div>
            )}
            {detail.business_id && (
              <Link href={`/dashboard/businesses/${detail.business_id}`} className={buttonClasses("link", "sm")}>View business profile</Link>
            )}
          </div>
        )}
      </Dialog>
      <ReasonDialog
        open={!!target}
        title={target?.next === "confirmed" ? "Confirm alert as fraud" : "Dismiss alert"}
        confirmLabel={target?.next === "confirmed" ? "Confirm fraud" : "Dismiss alert"}
        destructive={target?.next === "confirmed"}
        loading={update.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && update.mutate({ ...target, reason })}
      />
      <ReasonDialog
        open={!!batch}
        title={batch ? `${batch === "confirmed" ? "Confirm" : "Dismiss"} ${selected.length} alert${selected.length === 1 ? "" : "s"}` : ""}
        description="Each alert is resolved and audited separately with this reason."
        confirmLabel={batch === "confirmed" ? "Confirm selected" : "Dismiss selected"}
        destructive={batch === "confirmed"}
        loading={batchUpdate.isPending}
        onClose={() => setBatch(null)}
        onConfirm={(reason) => batch && batchUpdate.mutate({ next: batch, reason })}
      />
    </>
  );
}
