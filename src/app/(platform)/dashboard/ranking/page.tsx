"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { rankingApi } from "@/lib/api/endpoints";
import type { TierDetail } from "@/lib/api/types";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { KpiGrid, KpiTile, PageHeader, Table, Td, TierBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton } from "@/components/shared/states";
import { BackgroundActivity } from "@/components/business/background-activity";
import { ChartPanel } from "@/components/charts/chart";
import { buttonClasses } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

const score = (v: number | null | undefined) => (v == null ? null : (v * 100).toFixed(1));

export default function RankingPage() {
  const biz = useMyBusiness();
  return (
    <>
      <PageHeader
        title="Tier and ranking"
        description="Where your business stands among Verified businesses, what the score is made of and how to raise it."
        actions={<Link href="/dashboard/financials" className={buttonClasses("secondary")}>Update financials</Link>}
      />
      {biz.isPending ? (
        <KpiSkeleton count={4} />
      ) : biz.isError ? (
        <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />
      ) : !biz.data ? (
        <EmptyState
          title="No business profile"
          description="Create your profile and verify it to be ranked."
          action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
        />
      ) : (
        <Ranking businessId={biz.data.business_id} />
      )}
    </>
  );
}

function Ranking({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["tier", businessId], queryFn: () => rankingApi.detail(businessId) });
  if (q.isPending) return <KpiSkeleton count={4} />;
  if (q.isError) return <ErrorState title="Could not load your ranking" error={q.error} onRetry={() => q.refetch()} />;
  const d: TierDetail = q.data;
  const trend = [...d.history].reverse().filter((h) => h.score != null);
  return (
    <div className="space-y-4">
      {d.position == null && (
        <InlineAlert tone="warning" title={d.eligibility} role="status">
          {d.badge !== "verified" ? (
            <>Ranking needs the Verified badge. <Link className="underline" href="/dashboard/verification">Go to document verification</Link>.</>
          ) : (
            "Add your yearly figures to receive a position."
          )}
        </InlineAlert>
      )}
      <KpiGrid cols={4}>
        <KpiTile label="Tier" value={d.tier ? humanize(d.tier) : null} hint={d.description ?? undefined} />
        <KpiTile label="Ranking score" value={d.badge === "verified" ? score(d.score) : null} suffix="/ 100"
          info="Weighted score from revenue, revenue growth, business age, Trust Score and investor rating." />
        <KpiTile label="Position" value={d.position ? `#${d.position}` : null} hint={d.position ? `of ${d.total_ranked} ranked businesses` : undefined} />
        <KpiTile label="Position in sector" value={d.sector_position ? `#${d.sector_position}` : null} />
      </KpiGrid>

      {d.badge === "verified" && (
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="text-md font-semibold text-ink">What the score is made of</h2>
          <ul className="mt-4 space-y-3">
            {d.breakdown.map((f) => (
              <li key={f.key}>
                <div className="flex items-baseline justify-between gap-3 text-sm">
                  <span className="text-ink">{f.label} <span className="text-muted">({Math.round(f.effective_weight * 100)}% weight)</span></span>
                  <span className="tabular text-ink-2">
                    {f.available ? `${(f.points * 100).toFixed(1)} of ${(f.effective_weight * 100).toFixed(1)} points` : "Not available, left out"}
                  </span>
                </div>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-hover" role="img"
                  aria-label={`${f.label}: ${f.available ? `${Math.round((f.value ?? 0) * 100)} percent of maximum` : "not available"}`}>
                  <div className="h-full rounded-full bg-primary" style={{ width: `${Math.round((f.value ?? 0) * 100)}%` }} />
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-xs text-muted">
            Tier 1 needs {d.thresholds.tier_1 * 100} points and {d.thresholds.tier_1_years} years of figures; Tier 2 needs {d.thresholds.tier_2 * 100} points.
            Fewer than {d.thresholds.min_years} years of figures means Tier 3. Tiers are recalculated after every relevant change and once a day.
          </p>
        </section>
      )}

      {d.badge === "verified" && (d.next_tier || (d.suggestions?.length ?? 0) > 0) && (
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="text-md font-semibold text-ink">How to move up</h2>
          {d.next_tier && (
            <p className="mt-2 text-sm text-ink-2">
              To reach {humanize(d.next_tier.tier)}:{" "}
              {[
                d.next_tier.score_gap > 0 && `${(d.next_tier.score_gap * 100).toFixed(1)} more points`,
                d.next_tier.years_gap > 0 && `${d.next_tier.years_gap} more year(s) of figures`,
              ].filter(Boolean).join(" and ") || "recalculation is pending"}.
            </p>
          )}
          <ul className="mt-3 space-y-2 text-sm">
            {d.suggestions?.map((s) => (
              <li key={s.factor} className="text-ink-2">
                <span className="font-medium text-ink">{s.factor}</span> (up to {(s.possible_gain * 100).toFixed(1)} points): {s.advice}
              </li>
            ))}
          </ul>
        </section>
      )}

      {trend.length > 1 && (
        <ChartPanel
          title="Ranking score over time"
          type="line"
          series={{ labels: trend.map((h) => formatDateTime(h.computed_at)), datasets: [{ label: "Score", data: trend.map((h) => Math.round((h.score ?? 0) * 1000) / 10) }] }}
          insufficientMessage="At least three recalculations are needed to draw this chart."
        />
      )}

      {d.history.length > 0 && (
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 text-md font-semibold text-ink">History</h2>
          <Table caption="Tier history" head={["When", "Tier", "Score", "Reason for recalculation"]}>
            {d.history.slice(0, 10).map((h, i) => (
              <tr key={i}>
                <Td>{formatDateTime(h.computed_at)}</Td>
                <Td><TierBadge tier={h.tier} /></Td>
                <Td numeric>{score(h.score) ?? "—"}</Td>
                <Td>{h.trigger ? humanize(h.trigger) : "—"}</Td>
              </tr>
            ))}
          </Table>
        </section>
      )}
      <BackgroundActivity />
    </div>
  );
}
