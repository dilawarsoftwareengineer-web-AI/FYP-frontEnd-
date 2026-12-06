"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { Stat } from "@/components/shared/misc";
import { ErrorState, LoadingBlock, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { SeriesChart } from "@/components/charts/chart";
import { formatCurrency, formatPercentage, formatRatio, humanize, NOT_AVAILABLE } from "@/lib/utils";

function ChartCard({ businessId, type, title, kind }: { businessId: number; type: "revenue" | "profit" | "burn"; title: string; kind: "line" | "bar" }) {
  const q = useQuery({ queryKey: ["chart", businessId, type], queryFn: () => businessApi.chart(businessId, type) });
  return (
    <Card>
      <CardHeader title={title} />
      <CardContent>
        {q.isError && q.error instanceof ApiError && q.error.status === 404 ? (
          <p className="text-sm text-muted">Insufficient data for this chart.</p>
        ) : (
          <QueryState query={q} loadingRows={2}>{(s) => <SeriesChart series={s} title={title} type={kind} />}</QueryState>
        )}
      </CardContent>
    </Card>
  );
}

/** Predictive analytics (FR-9.1–9.5) and charts (FR-10.x). Shows "Not available" for unknown values. */
export function AnalyticsPanel({ businessId }: { businessId: number }) {
  const a = useQuery({ queryKey: ["analytics", businessId], queryFn: () => businessApi.analytics(businessId) });
  return (
    <div className="space-y-6">
      {a.isPending ? (
        <LoadingBlock rows={2} />
      ) : a.isError ? (
        a.error instanceof ApiError && a.error.status === 404 ? (
          <p className="rounded-lg border border-border bg-surface p-4 text-sm text-muted">Insufficient data to compute analytics. Financial records are required.</p>
        ) : (
          <ErrorState error={a.error} onRetry={() => a.refetch()} />
        )
      ) : (
        <>
          {a.data.insufficient_data && (
            <p role="status" className="rounded-md border border-warning/40 bg-warning/5 px-4 py-3 text-sm">
              Insufficient data for some predictions.{a.data.reasons?.length ? ` ${a.data.reasons.join(" ")}` : ""}
            </p>
          )}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Stat label="Success probability" value={formatRatio(a.data.success_prob)} />
            <Stat label="Risk category" value={a.data.risk ? humanize(a.data.risk) : NOT_AVAILABLE} />
            <Stat label="Expected ROI" value={formatPercentage(a.data.expected_roi)} />
            <Stat label="Health score" value={a.data.health_score ?? NOT_AVAILABLE} hint="0 to 100" />
            <Stat
              label="Runway"
              value={typeof a.data.runway === "number" ? `${a.data.runway.toFixed(1)} months` : NOT_AVAILABLE}
              hint={typeof a.data.burn_rate === "number" ? `Burn ${formatCurrency(a.data.burn_rate)}/month` : undefined}
            />
          </div>
          <div className="space-y-1 text-xs text-muted">
            {a.data.runway_note && <p>Runway: {a.data.runway_note}</p>}
            {a.data.expected_roi_basis && <p>Expected ROI basis: {a.data.expected_roi_basis}</p>}
            {a.data.model_version && (
              <p>
                Model version {a.data.model_version}
                {a.data.model_synthetic ? " (trained on synthetic data)" : ""}.
              </p>
            )}
            <p>{a.data.disclaimer ?? "Outputs are estimates for decision support and are not financial advice."}</p>
          </div>
        </>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard businessId={businessId} type="revenue" title="Revenue" kind="line" />
        <ChartCard businessId={businessId} type="profit" title="Profit" kind="bar" />
      </div>
      <ChartCard businessId={businessId} type="burn" title="Burn rate and runway" kind="bar" />
    </div>
  );
}
