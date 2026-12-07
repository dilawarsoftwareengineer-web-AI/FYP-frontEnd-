"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { KpiGrid, KpiTile } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton, LoadingBlock } from "@/components/shared/states";
import { ChartPanel } from "@/components/charts/chart";
import { formatCurrency, formatDateTime, formatPercentage, formatRatio, humanize } from "@/lib/utils";

const notFound = (e: unknown) => e instanceof ApiError && e.status === 404;
const noRetry404 = (n: number, e: unknown) => !notFound(e) && n < 2;

function BusinessChart({
  businessId,
  type,
  title,
  kind,
  takeaway,
  className,
}: {
  businessId: number;
  type: "revenue" | "profit" | "burn";
  title: string;
  kind: "line" | "bar";
  takeaway?: string;
  className?: string;
}) {
  const q = useQuery({ queryKey: ["chart", businessId, type], queryFn: () => businessApi.chart(businessId, type), retry: noRetry404 });
  if (q.isPending) {
    return (
      <section className={`rounded-lg border border-border bg-surface p-5 ${className ?? ""}`} aria-label={`${title} loading`}>
        <h2 className="mb-3 text-md font-semibold text-ink">{title}</h2>
        <LoadingBlock rows={3} label={`Loading ${title}`} />
      </section>
    );
  }
  if (q.isError && !notFound(q.error)) {
    return (
      <section className={`rounded-lg border border-border bg-surface p-5 ${className ?? ""}`}>
        <h2 className="mb-3 text-md font-semibold text-ink">{title}</h2>
        <ErrorState title={`Could not load ${title.toLowerCase()}`} error={q.error} onRetry={() => q.refetch()} />
      </section>
    );
  }
  return (
    <ChartPanel
      className={className}
      title={title}
      series={q.data ?? null}
      type={kind}
      takeaway={takeaway}
      insufficientMessage="Add at least three years of financial records to draw this chart."
    />
  );
}

/** Business predictive analytics (spec 4.9). Values the backend cannot compute show "Not available". */
export function BusinessAnalytics({ businessId }: { businessId: number }) {
  const a = useQuery({ queryKey: ["analytics", businessId], queryFn: () => businessApi.analytics(businessId), retry: noRetry404 });
  const d = a.data;
  return (
    <div className="space-y-4">
      {a.isPending ? (
        <KpiSkeleton count={5} />
      ) : a.isError ? (
        notFound(a.error) ? (
          <EmptyState
            title="Insufficient data to compute analytics"
            description="Analytics are computed from your financial records. Add at least one year to get started."
          />
        ) : (
          <ErrorState title="Could not load analytics" error={a.error} onRetry={() => a.refetch()} />
        )
      ) : (
        <>
          {d!.insufficient_data && (
            <InlineAlert tone="warning" title="Insufficient data for some predictions" role="status">
              {d!.reasons?.length ? d!.reasons.join(" ") : "Add more financial years to improve accuracy."}
            </InlineAlert>
          )}
          <KpiGrid cols={4} className="xl:grid-cols-5">
            <KpiTile label="Success probability" value={d!.success_prob == null ? null : formatRatio(d!.success_prob)} info="Model estimate of the probability of raising funding, from your financial records." />
            <KpiTile label="Risk category" value={d!.risk ? humanize(d!.risk) : null} />
            <KpiTile label="Expected ROI" value={d!.expected_roi == null ? null : formatPercentage(d!.expected_roi)} hint={d!.expected_roi_basis ?? undefined} />
            <KpiTile label="Health score" value={d!.health_score ?? null} suffix={d!.health_score != null ? "/ 100" : undefined} />
            <KpiTile
              label="Runway"
              value={typeof d!.runway === "number" ? d!.runway.toFixed(1) : null}
              suffix={typeof d!.runway === "number" ? "months" : undefined}
              hint={typeof d!.burn_rate === "number" ? `Burn ${formatCurrency(d!.burn_rate)} / month` : d!.runway_note ?? "Add monthly expenses and cash balance"}
            />
          </KpiGrid>
        </>
      )}
      <div className="grid gap-4 xl:grid-cols-2">
        <BusinessChart businessId={businessId} type="revenue" title="Revenue by year (PKR)" kind="line" />
        <BusinessChart businessId={businessId} type="profit" title="Profit by year (PKR)" kind="bar" />
      </div>
      <BusinessChart businessId={businessId} type="burn" title="Burn rate and runway" kind="bar" />
      {d && (
        <div className="space-y-1 border-t border-border pt-3 text-xs text-muted">
          {d.runway_note && typeof d.burn_rate === "number" && <p>Runway: {d.runway_note}</p>}
          {d.model_version && (
            <p>
              Method: model version {d.model_version}
              {d.model_synthetic ? " (trained on synthetic data)" : ""}
              {d.computed_at ? `, computed ${formatDateTime(d.computed_at)}` : ""}.
            </p>
          )}
          <p>{d.disclaimer ?? "Outputs are estimates for decision support and are not financial advice."}</p>
        </div>
      )}
    </div>
  );
}
