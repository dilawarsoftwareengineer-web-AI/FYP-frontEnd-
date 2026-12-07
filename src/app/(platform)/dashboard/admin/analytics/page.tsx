"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import Link from "next/link";
import { adminApi, adminExtraApi } from "@/lib/api/endpoints";
import type { PlatformAnalytics } from "@/lib/api/types";
import { CompactSelect, KpiGrid, KpiTile, PageHeader } from "@/components/shared/misc";
import { KpiSkeleton, QueryState, Skeleton } from "@/components/shared/states";
import { ChartPanel } from "@/components/charts/chart";
import { formatNumber, formatRatio, humanize } from "@/lib/utils";

const PERIODS = [
  { value: "7", label: "Last 7 days" },
  { value: "30", label: "Last 30 days" },
  { value: "90", label: "Last 90 days" },
  { value: "365", label: "Last 12 months" },
];
const ROLES = ["business", "investor", "admin"];

function View({ data, periodLabel }: { data: PlatformAnalytics; periodLabel: string }) {
  const ug = data.user_growth;
  const mc = data.match_conversion;
  const vt = data.verification_throughput;
  const newUsers = ug ? Object.values(ug.new_in_period ?? {}).reduce((a, b) => a + b, 0) : null;
  const usersChart = ug
    ? {
        labels: ROLES.map(humanize),
        datasets: [
          { label: "Total", data: ROLES.map((r) => ug.total?.[r] ?? null) },
          { label: `New, ${periodLabel.toLowerCase()}`, data: ROLES.map((r) => ug.new_in_period?.[r] ?? null) },
        ],
      }
    : null;
  const badgeKeys = Object.keys(vt?.badges ?? {}).sort((a, b) => (vt?.badges[b] ?? 0) - (vt?.badges[a] ?? 0));
  const badgeChart = vt ? { labels: badgeKeys.map(humanize), datasets: [{ label: "Businesses", data: badgeKeys.map((k) => vt.badges[k]) }] } : null;
  return (
    <div className="space-y-6">
      <KpiGrid cols={4}>
        <KpiTile label="New users" value={newUsers === null ? null : formatNumber(newUsers)} period={periodLabel} />
        <KpiTile
          label="Match conversion"
          value={mc?.rate == null ? null : formatRatio(mc.rate, 1)}
          hint={mc ? `${formatNumber(mc.conversations_total)} conversations from ${formatNumber(mc.matched_pairs)} matches` : undefined}
          info="Share of matched investor-business pairs that started a conversation."
        />
        <KpiTile label="Documents processed" value={vt ? formatNumber(vt.documents_processed) : null} hint={vt ? `${formatNumber(vt.documents_uploaded)} uploaded` : undefined} period={periodLabel} />
        <KpiTile label="Businesses verified" value={vt ? formatNumber(vt.businesses_verified_in_period) : null} period={periodLabel} href="/dashboard/admin/verification" />
      </KpiGrid>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChartPanel
          title="Users by role (accounts)"
          description={`Total accounts and new sign-ups, ${periodLabel.toLowerCase()}`}
          series={usersChart}
          type="bar"
          minPoints={1}
          csv
          insufficientMessage="No user records are available yet."
          ariaLabel="Bar chart of total and new user accounts by role"
        />
        <ChartPanel
          title="Businesses by verification badge (count)"
          description="Current badge for every business profile"
          series={badgeChart}
          type="bar"
          horizontal
          minPoints={1}
          csv
          insufficientMessage="No business profiles have a verification badge yet."
          ariaLabel="Horizontal bar chart of businesses by verification badge, largest first"
        />
      </div>
      <p className="text-sm text-muted">All values are counts from platform records. Each chart has a table view and CSV download.</p>
    </div>
  );
}

const SERIES = [
  { key: "registrations", label: "Sign-ups" },
  { key: "verifications", label: "Verifications" },
  { key: "documents_uploaded", label: "Documents uploaded" },
  { key: "reviews", label: "Reviews" },
];

function Trends({ period, periodLabel }: { period: number; periodLabel: string }) {
  const bucket: "day" | "week" = period > 90 ? "week" : "day";
  const q = useQuery({ queryKey: ["admin", "timeseries", period, bucket], queryFn: () => adminExtraApi.timeseries(period, bucket) });
  return (
    <QueryState query={q} errorTitle="Could not load activity over time" loading={<Skeleton className="h-80" />}>
      {(d) => {
        const first = d.series[SERIES[0].key] ?? [];
        const series = first.length
          ? {
              labels: first.map((p) => p.period_start),
              datasets: SERIES.map((s) => ({ label: s.label, data: (d.series[s.key] ?? []).map((p) => p.count) })),
            }
          : null;
        return (
          <ChartPanel
            title={`Activity per ${bucket} (count)`}
            description={`Sign-ups, verifications, documents and reviews, ${periodLabel.toLowerCase()}`}
            series={series}
            type="line"
            minPoints={2}
            csv
            insufficientMessage="Not enough activity records for this period."
            ariaLabel={`Line chart of platform activity per ${bucket}`}
          />
        );
      }}
    </QueryState>
  );
}

export default function AdminAnalyticsPage() {
  const [period, setPeriod] = useState("30");
  const periodLabel = PERIODS.find((p) => p.value === period)?.label ?? "";
  const q = useQuery({ queryKey: ["admin", "analytics", Number(period)], queryFn: () => adminApi.analytics(Number(period)) });
  return (
    <>
      <PageHeader
        title="Platform analytics"
        meta="Sign-ups, verifications and matches across the platform (FR-12.5)."
        actions={<CompactSelect label="Period" value={period} onChange={setPeriod} options={PERIODS} />}
      />
      <QueryState
        query={q}
        errorTitle="Could not load platform analytics"
        loading={
          <div className="space-y-6" aria-busy="true">
            <KpiSkeleton count={4} />
            <div className="grid gap-4 lg:grid-cols-2"><Skeleton className="h-80" /><Skeleton className="h-80" /></div>
          </div>
        }
      >
        {(d) => <View data={d} periodLabel={periodLabel} />}
      </QueryState>
      <div className="mt-6 space-y-3">
        <Trends period={Number(period)} periodLabel={periodLabel} />
        <p className="text-sm text-muted">Background report jobs, including failures, are listed on the <Link href="/dashboard/admin/jobs" className="text-primary hover:underline">jobs page</Link>.</p>
      </div>
    </>
  );
}
