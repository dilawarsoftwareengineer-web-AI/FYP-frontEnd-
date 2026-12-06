"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/providers/auth-provider";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { businessApi, investorApi, recommendationApi, toPage } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { PageHeader, Stat, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { formatCurrency, formatRatio, humanize, NOT_AVAILABLE } from "@/lib/utils";

function BusinessOverview() {
  const biz = useMyBusiness();
  const analytics = useQuery({
    queryKey: ["analytics", biz.data?.business_id],
    queryFn: () => businessApi.analytics(biz.data!.business_id),
    enabled: !!biz.data,
  });
  if (biz.isPending) return <LoadingBlock />;
  if (biz.isError) return <ErrorState error={biz.error} onRetry={() => biz.refetch()} />;
  const b = biz.data;
  if (!b) {
    return (
      <EmptyState
        title="Complete your business profile"
        description="Investors can only discover your business after you create a profile and add financial records."
        action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
      />
    );
  }
  const a = analytics.data;
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Trust Score" value={b.trust_score ?? NOT_AVAILABLE} hint="From document verification" />
        <Stat label="Badge" value={<VerificationBadge badge={b.badge} />} />
        <Stat label="Tier" value={<TierBadge tier={b.tier} />} />
        <Stat label="Funding sought" value={formatCurrency(b.funding_sought)} />
      </div>
      <Card>
        <CardHeader title="Analytics summary" actions={<Link href="/dashboard/analytics" className={buttonClasses("secondary", "sm")}>View analytics</Link>} />
        <CardContent>
          {analytics.isPending ? (
            <LoadingBlock rows={1} />
          ) : analytics.isError ? (
            analytics.error instanceof ApiError && analytics.error.status === 404 ? (
              <p className="text-sm text-muted">Insufficient data. Add financial records to generate analytics.</p>
            ) : (
              <ErrorState error={analytics.error} onRetry={() => analytics.refetch()} />
            )
          ) : (
            <dl className="grid gap-4 sm:grid-cols-3">
              <div><dt className="text-xs text-muted">Success probability</dt><dd className="tabular font-semibold">{formatRatio(a?.success_prob)}</dd></div>
              <div><dt className="text-xs text-muted">Risk category</dt><dd className="font-semibold">{humanize(a?.risk)}</dd></div>
              <div><dt className="text-xs text-muted">Health score</dt><dd className="tabular font-semibold">{a?.health_score ?? NOT_AVAILABLE}</dd></div>
            </dl>
          )}
        </CardContent>
      </Card>
      <div className="grid gap-4 md:grid-cols-3">
        {[
          ["/dashboard/financials", "Financial records", "Add or update year-wise figures."],
          ["/dashboard/verification", "Document verification", "Upload documents to raise your Trust Score."],
          ["/dashboard/fundability-report", "Fundability report", "Download your diagnostic PDF."],
        ].map(([href, t, d]) => (
          <Link key={href} href={href} className="rounded-lg border border-border bg-surface p-4 hover:border-primary">
            <p className="font-medium">{t}</p>
            <p className="mt-1 text-sm text-muted">{d}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}

function InvestorOverview() {
  const profile = useQuery({
    queryKey: ["investor", "me"],
    queryFn: async () => {
      try {
        return await investorApi.me();
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }
    },
  });
  const recs = useQuery({
    queryKey: ["recommendations", 1, 5],
    queryFn: async () => toPage(await recommendationApi.list(1, 5), 1, 5),
    enabled: !!profile.data,
  });
  if (profile.isPending) return <LoadingBlock />;
  if (profile.isError) return <ErrorState error={profile.error} onRetry={() => profile.refetch()} />;
  if (!profile.data) {
    return (
      <EmptyState
        title="Set your investment preferences"
        description="Recommendations are based on your sectors, stages and ticket size."
        action={<Link href="/dashboard/investor-profile" className={buttonClasses("primary")}>Set preferences</Link>}
      />
    );
  }
  const p = profile.data;
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Sectors" value={p.sectors.length || NOT_AVAILABLE} />
        <Stat label="Ticket range" value={`${formatCurrency(p.ticket_min)} – ${formatCurrency(p.ticket_max)}`} />
        <Stat label="Visibility" value={humanize(p.visibility)} />
      </div>
      <Card>
        <CardHeader title="Top recommendations" actions={<Link href="/dashboard/recommendations" className={buttonClasses("secondary", "sm")}>View all</Link>} />
        <CardContent>
          <QueryState
            query={recs}
            isEmpty={(d) => d.items.length === 0}
            empty={<EmptyState title="No recommendations yet" description="Recommendations appear once verified businesses match your preferences." />}
          >
            {(d) => (
              <ul className="divide-y divide-border">
                {d.items.map((r) => (
                  <li key={r.business_id} className="flex items-center justify-between gap-3 py-3">
                    <div>
                      <Link href={`/dashboard/businesses/${r.business_id}`} className="font-medium hover:text-primary">{r.name ?? `Business #${r.business_id}`}</Link>
                      <p className="text-xs text-muted">{r.sector ?? ""}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <TierBadge tier={r.tier} />
                      <span className="tabular text-sm font-semibold">{formatRatio(r.score)} match</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </QueryState>
        </CardContent>
      </Card>
    </div>
  );
}

export default function OverviewPage() {
  const { user } = useAuth();
  return (
    <>
      <PageHeader title="Overview" description={user?.role === "business" ? "Your profile, verification and analytics at a glance." : "Your preferences and latest matches."} />
      {user?.role === "business" ? <BusinessOverview /> : user?.role === "investor" ? <InvestorOverview /> : null}
    </>
  );
}
