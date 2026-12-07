"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FileCheck2, ScrollText } from "lucide-react";
import { adminApi } from "@/lib/api/endpoints";
import type { AuditLog, BusinessProfile } from "@/lib/api/types";
import { DataTable, KpiGrid, KpiTile, PageHeader, VerificationBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { ChartPanel } from "@/components/charts/chart";
import { buttonClasses } from "@/components/ui/button";
import { formatDate, formatDateTime, formatNumber, formatRatio, humanize } from "@/lib/utils";

const ROLES = ["business", "investor", "admin"];

function waiting(iso: string | null | undefined) {
  if (!iso) return "—";
  const ms = Date.now() - new Date(iso).getTime();
  if (!Number.isFinite(ms) || ms < 0) return "—";
  const h = Math.floor(ms / 3_600_000);
  return h >= 24 ? `${Math.floor(h / 24)}d ${h % 24}h` : `${h}h`;
}

export default function AdminOverviewPage() {
  const analytics = useQuery({ queryKey: ["admin", "analytics", 30], queryFn: () => adminApi.analytics(30) });
  const queue = useQuery({ queryKey: ["admin", "verifications", "pending", "overview"], queryFn: () => adminApi.verifications({ badge: "pending", page: 1, size: 5 }) });
  const audit = useQuery({ queryKey: ["admin", "audit", "recent"], queryFn: () => adminApi.auditLogs({ page: 1, size: 6 }) });
  const m = analytics.data?.moderation;
  const ug = analytics.data?.user_growth;
  const newUsers = ug ? Object.values(ug.new_in_period ?? {}).reduce((a, b) => a + b, 0) : null;
  const unavailable = (loading: boolean) => (loading ? "…" : null);

  // Oldest first within the loaded slice.
  const queueRows = [...(queue.data?.items ?? [])].sort((a, b) => (a.updated_at ?? "").localeCompare(b.updated_at ?? ""));
  const oldest = queueRows[0];
  const queueCols: DataColumn<BusinessProfile>[] = [
    { key: "name", header: "Business", mobile: "title", cell: (b) => <span className="font-medium text-ink">{b.name}</span> },
    { key: "sector", header: "Sector", cell: (b) => b.sector ?? "—" },
    { key: "badge", header: "Badge", mobile: "status", cell: (b) => <VerificationBadge dot badge={b.badge} /> },
    { key: "waiting", header: "Waiting", numeric: true, cell: (b) => waiting(b.updated_at) },
  ];
  const signups = ug
    ? { labels: ROLES.map(humanize), datasets: [{ label: "New accounts, last 30 days", data: ROLES.map((r) => ug.new_in_period?.[r] ?? null) }] }
    : null;

  return (
    <>
      <PageHeader
        title="Overview"
        meta={new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}
        actions={<Link href="/dashboard/admin/analytics" className={buttonClasses("secondary", "md")}>Open analytics</Link>}
      />
      <div className="space-y-6">
        <KpiGrid cols={4}>
          <KpiTile
            label="Pending verifications"
            value={queue.isError ? null : queue.data ? formatNumber(queue.data.total) : unavailable(queue.isPending)}
            hint={oldest ? `Oldest waiting ${waiting(oldest.updated_at)}` : undefined}
            href="/dashboard/admin/verification"
          />
          <KpiTile label="Open fraud alerts" value={m ? formatNumber(m.open_alerts) : unavailable(analytics.isPending)} href="/dashboard/admin/fraud" />
          <KpiTile label="New users" value={newUsers === null ? unavailable(analytics.isPending) : formatNumber(newUsers)} period="Last 30 days" href="/dashboard/admin/users" />
          <KpiTile label="Reviews pending moderation" value={m ? formatNumber(m.pending_reviews) : unavailable(analytics.isPending)} href="/dashboard/admin/moderation" />
        </KpiGrid>

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="min-w-0 space-y-4 lg:col-span-2">
            <section aria-labelledby="queue-title" className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h2 id="queue-title" className="text-md font-semibold text-ink">Verification queue, oldest first</h2>
                <Link href="/dashboard/admin/verification" className={buttonClasses("link", "sm")}>View all</Link>
              </div>
              <DataTable
                caption="Pending verifications, oldest first"
                columns={queueCols}
                rows={queueRows}
                rowKey={(b) => b.business_id}
                loading={queue.isPending}
                error={queue.isError ? queue.error : undefined}
                onRetry={() => queue.refetch()}
                rowHref={() => "/dashboard/admin/verification"}
                minWidth={520}
                empty={<EmptyState bordered={false} icon={FileCheck2} title="Queue is clear" description="No verifications are waiting for review." />}
                rowActions={(b) => (
                  <Link href="/dashboard/admin/verification" className={buttonClasses("ghost", "sm")} aria-label={`Review ${b.name}`}>Review</Link>
                )}
              />
            </section>
            <ChartPanel
              title="Sign-ups by role, last 30 days (accounts)"
              series={signups}
              type="bar"
              minPoints={1}
              insufficientMessage={analytics.isError ? "Analytics could not be loaded." : "No sign-up records are available yet."}
              ariaLabel="Bar chart of new accounts by role over the last 30 days"
            />
          </div>

          <div className="min-w-0 space-y-4">
            <Card>
              <CardHeader title="Platform activity" description="Last 30 days" />
              <CardContent>
                {analytics.isPending ? (
                  <LoadingBlock rows={3} label="Loading activity" />
                ) : analytics.isError ? (
                  <ErrorState error={analytics.error} title="Could not load activity" onRetry={() => analytics.refetch()} />
                ) : (
                  <dl className="divide-y divide-border text-sm">
                    <div className="flex justify-between gap-2 py-2"><dt className="text-muted">Match conversion</dt><dd className="tabular font-medium text-ink">{formatRatio(analytics.data.match_conversion?.rate, 1)}</dd></div>
                    <div className="flex justify-between gap-2 py-2"><dt className="text-muted">Documents processed</dt><dd className="tabular font-medium text-ink">{formatNumber(analytics.data.verification_throughput?.documents_processed)}</dd></div>
                    <div className="flex justify-between gap-2 py-2"><dt className="text-muted">Businesses verified</dt><dd className="tabular font-medium text-ink">{formatNumber(analytics.data.verification_throughput?.businesses_verified_in_period)}</dd></div>
                  </dl>
                )}
              </CardContent>
            </Card>
            <Card aria-labelledby="audit-title">
              <CardHeader titleId="audit-title" title="Recent audit log" actions={<Link href="/dashboard/admin/audit" className={buttonClasses("link", "sm")}>View all</Link>} />
              <CardContent>
                {audit.isPending ? (
                  <LoadingBlock rows={4} label="Loading audit log" />
                ) : audit.isError ? (
                  <ErrorState error={audit.error} title="Could not load audit log" onRetry={() => audit.refetch()} />
                ) : audit.data.items.length === 0 ? (
                  <EmptyState bordered={false} icon={ScrollText} title="No audit entries yet" />
                ) : (
                  <ul className="divide-y divide-border text-sm">
                    {audit.data.items.map((l: AuditLog) => (
                      <li key={String(l.id)} className="py-2">
                        <p className="font-medium text-ink">{humanize(l.action)}</p>
                        <p className="tabular text-xs text-muted">
                          {l.actor_id != null ? `User #${l.actor_id}` : "System"} · <time dateTime={l.timestamp} title={formatDateTime(l.timestamp)}>{formatDate(l.timestamp)}</time>
                        </p>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </>
  );
}
