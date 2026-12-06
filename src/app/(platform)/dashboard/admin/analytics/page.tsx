"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api/endpoints";
import type { PlatformAnalytics } from "@/lib/api/types";
import { PageHeader, Stat } from "@/components/shared/misc";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { SeriesChart } from "@/components/charts/chart";
import { formatNumber, formatRatio, humanize } from "@/lib/utils";

function View({ data }: { data: PlatformAnalytics }) {
  const ug = data.user_growth;
  const mc = data.match_conversion;
  const vt = data.verification_throughput;
  const roles = ["business", "investor", "admin"];
  const usersChart = ug
    ? {
        labels: roles.map(humanize),
        datasets: [
          { label: "Total", data: roles.map((r) => ug.total?.[r] ?? null) },
          { label: `New in last ${data.period_days ?? ""} days`, data: roles.map((r) => ug.new_in_period?.[r] ?? null) },
        ],
      }
    : null;
  const badgeKeys = Object.keys(vt?.badges ?? {});
  const badgeChart = vt ? { labels: badgeKeys.map(humanize), datasets: [{ label: "Businesses", data: badgeKeys.map((k) => vt.badges[k]) }] } : null;
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Match conversion" value={formatRatio(mc?.rate, 1)} hint={mc ? `${formatNumber(mc.conversations_total)} conversations from ${formatNumber(mc.matched_pairs)} matches` : undefined} />
        <Stat label="Documents uploaded" value={formatNumber(vt?.documents_uploaded)} hint="In period" />
        <Stat label="Documents processed" value={formatNumber(vt?.documents_processed)} hint="In period" />
        <Stat label="Businesses verified" value={formatNumber(vt?.businesses_verified_in_period)} hint="In period" />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Users by role" />
          <CardContent><SeriesChart series={usersChart} title="Users by role" type="bar" /></CardContent>
        </Card>
        <Card>
          <CardHeader title="Verification badges" />
          <CardContent><SeriesChart series={badgeChart} title="Businesses by verification badge" type="bar" /></CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function AdminAnalyticsPage() {
  const [period, setPeriod] = useState(30);
  const q = useQuery({ queryKey: ["admin", "analytics", period], queryFn: () => adminApi.analytics(period) });
  return (
    <>
      <PageHeader
        title="Platform Analytics"
        description="All values are counts from platform records (FR-12.5)."
        actions={
          <div className="w-44">
            <Select
              aria-label="Period"
              options={[{ value: "7", label: "Last 7 days" }, { value: "30", label: "Last 30 days" }, { value: "90", label: "Last 90 days" }, { value: "365", label: "Last 12 months" }]}
              value={String(period)}
              onChange={(e) => setPeriod(Number(e.target.value))}
            />
          </div>
        }
      />
      <QueryState query={q}>{(d) => <View data={d} />}</QueryState>
    </>
  );
}
