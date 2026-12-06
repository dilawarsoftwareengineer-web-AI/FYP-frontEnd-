"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api/endpoints";
import { PageHeader, Stat } from "@/components/shared/misc";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { formatNumber, formatRatio, NOT_AVAILABLE } from "@/lib/utils";

export default function AdminOverviewPage() {
  const analytics = useQuery({ queryKey: ["admin", "analytics", 30], queryFn: () => adminApi.analytics(30) });
  const pendingVer = useQuery({ queryKey: ["admin", "verifications", "pending", "count"], queryFn: () => adminApi.verifications({ badge: "pending", page: 1, size: 1 }) });
  const m = analytics.data?.moderation;
  const loadingText = analytics.isError ? NOT_AVAILABLE : "…";
  return (
    <>
      <PageHeader title="Administration" description="Queues that need attention and platform activity for the last 30 days." />
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-3">
          <Link href="/dashboard/admin/verification" className="block">
            <Stat label="Verifications pending" value={pendingVer.isError ? NOT_AVAILABLE : pendingVer.data ? formatNumber(pendingVer.data.total) : "…"} />
          </Link>
          <Link href="/dashboard/admin/fraud" className="block"><Stat label="Open fraud alerts" value={m ? formatNumber(m.open_alerts) : loadingText} /></Link>
          <Link href="/dashboard/admin/moderation" className="block"><Stat label="Reviews pending moderation" value={m ? formatNumber(m.pending_reviews) : loadingText} /></Link>
        </div>
        <Card>
          <CardHeader title="Platform activity (30 days)" actions={<Link href="/dashboard/admin/analytics" className={buttonClasses("secondary", "sm")}>Open analytics</Link>} />
          <CardContent>
            <QueryState query={analytics} loadingRows={1}>
              {(d) => (
                <dl className="tabular grid gap-4 sm:grid-cols-3">
                  <div><dt className="text-xs text-muted">Match conversion</dt><dd className="font-semibold">{formatRatio(d.match_conversion?.rate, 1)}</dd></div>
                  <div>
                    <dt className="text-xs text-muted">New users</dt>
                    <dd className="font-semibold">{d.user_growth ? formatNumber(Object.values(d.user_growth.new_in_period ?? {}).reduce((a, b) => a + b, 0)) : NOT_AVAILABLE}</dd>
                  </div>
                  <div><dt className="text-xs text-muted">Documents processed</dt><dd className="font-semibold">{formatNumber(d.verification_throughput?.documents_processed)}</dd></div>
                </dl>
              )}
            </QueryState>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
