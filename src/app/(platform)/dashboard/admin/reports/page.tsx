"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Flag } from "lucide-react";
import { adminReportsApi, type ProfileReport, type ReviewReport } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { DataTable, PageHeader, Pagination, ReasonDialog, StatusBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { Tabs } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

type Kind = "profile" | "review";
type StatusTab = "open" | "upheld" | "dismissed" | "all";
type Decision = "uphold" | "dismiss";
type Row = (ProfileReport & { kind: "profile" }) | (ReviewReport & { kind: "review" });

function targetLink(r: Row) {
  if (r.kind === "review") {
    return r.review ? (
      <Link href={`/dashboard/businesses/${r.review.business_id}`} className="text-primary hover:underline">Review #{r.review_id} ({r.review.stars} of 5)</Link>
    ) : `Review #${r.review_id}`;
  }
  const href = r.target_type === "business" ? `/dashboard/businesses/${r.target_id}` : `/dashboard/investors/${r.target_id}`;
  return <Link href={href} className="text-primary hover:underline">{humanize(r.target_type)} #{r.target_id}</Link>;
}

export default function AdminReportsPage() {
  const qc = useQueryClient();
  const [kind, setKind] = useState<Kind>("profile");
  const [status, setStatus] = useState<StatusTab>("open");
  const [page, setPage] = useState(1);
  const [target, setTarget] = useState<{ row: Row; decision: Decision } | null>(null);
  const st = status === "all" ? undefined : status;
  const q = useQuery({
    queryKey: ["admin", "reports", kind, st ?? "", page],
    queryFn: async (): Promise<{ items: Row[]; total: number; page: number; size: number }> => {
      if (kind === "profile") {
        const d = await adminReportsApi.profileReports({ status: st, page, size: 20 });
        return { ...d, items: d.items.map((r) => ({ ...r, kind: "profile" as const })) };
      }
      const d = await adminReportsApi.reviewReports({ status: st, page, size: 20 });
      return { ...d, items: d.items.map((r) => ({ ...r, kind: "review" as const })) };
    },
    placeholderData: keepPreviousData,
  });
  const resolve = useMutation({
    mutationFn: async ({ row, decision, reason }: { row: Row; decision: Decision; reason: string }): Promise<unknown> =>
      row.kind === "profile" ? adminReportsApi.resolveProfileReport(row.id, decision, reason) : adminReportsApi.resolveReviewReport(row.id, decision, reason),
    onSuccess: (_d, v) => {
      toast.success(v.decision === "uphold" ? (v.row.kind === "review" ? "Report upheld and review removed." : "Report upheld.") : "Report dismissed.");
      setTarget(null);
      qc.invalidateQueries({ queryKey: ["admin", "reports"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const columns: DataColumn<Row>[] = [
    { key: "target", header: "Reported", mobile: "title", cell: (r) => <span className="font-medium">{targetLink(r)}</span> },
    { key: "reason", header: "Reporter's reason", cell: (r) => <span className="line-clamp-2 max-w-md">{r.reason}</span> },
    ...(kind === "review"
      ? [{ key: "review", header: "Review text", cell: (r: Row) => <span className="line-clamp-2 max-w-sm text-muted">{r.kind === "review" ? r.review?.text ?? "" : ""}</span> }]
      : []),
    { key: "status", header: "Status", mobile: "status", cell: (r) => <StatusBadge dot status={r.status} /> },
    { key: "created", header: "Reported at", numeric: true, className: "whitespace-nowrap", cell: (r) => formatDateTime(r.created_at) },
  ];

  return (
    <>
      <PageHeader
        title="Profile and review reports"
        meta="Reports submitted by users. Upholding or dismissing requires a reason and is recorded in the audit log (FR-12.4, BR-12)."
        tabs={
          <Tabs<Kind>
            label="Report type"
            idBase="report-kind"
            value={kind}
            onChange={(v) => { setKind(v); setPage(1); }}
            items={[{ value: "profile", label: "Profile reports" }, { value: "review", label: "Review reports" }]}
          />
        }
      />
      <div className="mb-3">
        <Tabs<StatusTab>
          label="Report status"
          idBase="report-status"
          value={status}
          onChange={(v) => { setStatus(v); setPage(1); }}
          items={[
            { value: "open", label: "Open", count: status === "open" ? q.data?.total : undefined },
            { value: "upheld", label: "Upheld" },
            { value: "dismissed", label: "Dismissed" },
            { value: "all", label: "All" },
          ]}
        />
      </div>
      <DataTable
        caption={kind === "profile" ? "Profile reports" : "Review reports"}
        columns={columns}
        rows={q.data?.items}
        rowKey={(r) => `${r.kind}-${r.id}`}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        minWidth={760}
        empty={<EmptyState bordered={false} icon={Flag} title={status === "open" ? "No open reports" : "No reports"} />}
        rowActions={(r) =>
          r.status === "open" ? (
            <div className="flex justify-end gap-2">
              <Button size="sm" variant="secondary" onClick={() => setTarget({ row: r, decision: "dismiss" })}>Dismiss</Button>
              <Button size="sm" variant="danger" onClick={() => setTarget({ row: r, decision: "uphold" })}>Uphold</Button>
            </div>
          ) : (
            <span className="text-xs text-muted">{r.resolution_reason}</span>
          )
        }
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} /> : undefined}
      />
      <ReasonDialog
        open={!!target}
        title={target ? `${target.decision === "uphold" ? "Uphold" : "Dismiss"} report #${target.row.id}` : ""}
        description={target?.decision === "uphold" && target.row.kind === "review" ? "Upholding removes the review from the business profile." : undefined}
        confirmLabel={target?.decision === "uphold" ? "Uphold report" : "Dismiss report"}
        destructive={target?.decision === "uphold"}
        loading={resolve.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && resolve.mutate({ ...target, reason })}
      />
    </>
  );
}
