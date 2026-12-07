"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { KpiGrid, KpiTile, PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button, buttonClasses } from "@/components/ui/button";
import { downloadBlob, formatRatio, humanize } from "@/lib/utils";

const CONTENTS: [string, string][] = [
  ["Profile summary", "Business details, Trust Score, verification badge and tier."],
  ["Financial trends", "Year-wise revenue, margin and growth from your records."],
  ["Sector benchmarks", "Comparison with sector peers where sufficient data exists."],
  ["Recommended actions", "Prioritised steps to improve fundability."],
];

export default function FundabilityReportPage() {
  const biz = useMyBusiness();
  const analytics = useQuery({
    queryKey: ["analytics", biz.data?.business_id],
    queryFn: () => businessApi.analytics(biz.data!.business_id),
    enabled: !!biz.data,
    retry: (n, e) => !(e instanceof ApiError && e.status === 404) && n < 2,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function download() {
    setLoading(true);
    setError(null);
    try {
      const blob = await businessApi.fundabilityReport();
      downloadBlob(blob, `fundability-report-${new Date().toISOString().slice(0, 10)}.pdf`);
      toast.success("Report downloaded.");
    } catch (e) {
      const msg =
        e instanceof ApiError && e.status === 409
          ? "Your profile is incomplete. Complete the business profile and add at least one financial record first."
          : errorMessage(e);
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  const b = biz.data;
  const a = analytics.data;
  const noAnalytics = analytics.isError && analytics.error instanceof ApiError && analytics.error.status === 404;

  return (
    <>
      <PageHeader
        title="Fundability report"
        description="A PDF diagnostic generated from your profile, financial records, verification status and analytics (FR-9.6)."
        actions={
          <Button onClick={download} loading={loading} loadingLabel="Preparing report" icon={<Download className="size-4" aria-hidden />} disabled={biz.data === null}>
            Download report
          </Button>
        }
      />
      <div className="space-y-4">
        {error && (
          <InlineAlert tone="danger" title="Could not generate the report" role="alert">
            {error}
          </InlineAlert>
        )}
        {biz.isPending ? (
          <KpiSkeleton count={4} />
        ) : biz.isError ? (
          <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />
        ) : !b ? (
          <EmptyState
            title="Create your business profile first"
            description="The report is generated from your profile and financial records."
            action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
          />
        ) : (
          <section aria-label="Report inputs">
            <KpiGrid cols={4}>
              <KpiTile label="Trust score" value={b.trust_score ?? null} suffix={b.trust_score != null ? "/ 100" : undefined} hint={b.trust_score == null ? "Upload verification documents" : "From document verification"} href="/dashboard/verification" />
              <KpiTile label="Verification" value={<VerificationBadge badge={b.badge} />} />
              <KpiTile label="Tier" value={<TierBadge tier={b.tier} />} />
              <KpiTile
                label="Success probability"
                value={analytics.isPending ? "…" : a ? formatRatio(a.success_prob) : null}
                hint={noAnalytics ? "Add financial records to generate" : a ? `Risk: ${humanize(a.risk)}` : analytics.isError ? "Could not load analytics" : undefined}
                href="/dashboard/analytics"
              />
            </KpiGrid>
          </section>
        )}
        <Card aria-labelledby="report-contents">
          <CardHeader titleId="report-contents" title="What the report contains" />
          <CardContent className="p-0">
            <dl className="divide-y divide-border">
              {CONTENTS.map(([t, d]) => (
                <div key={t} className="grid gap-1 px-4 py-3 sm:grid-cols-[220px_1fr] sm:gap-4 sm:px-5">
                  <dt className="text-sm font-medium text-ink">{t}</dt>
                  <dd className="text-sm text-ink-2">{d}</dd>
                </div>
              ))}
            </dl>
          </CardContent>
        </Card>
        <p className="text-xs text-muted">
          Method: the report combines your saved profile, verified documents and the predictive analytics computed from your financial records. It is informational and is not financial advice.
        </p>
      </div>
    </>
  );
}
