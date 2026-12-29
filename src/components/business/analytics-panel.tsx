"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { Stat } from "@/components/shared/misc";
import { ErrorState, LoadingBlock, QueryState } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { SeriesChart, yearOnYear } from "@/components/charts/chart";
import { formatCurrency, formatPercentage, formatRatio, humanize, NOT_AVAILABLE } from "@/lib/utils";

function ChartCard({ businessId, type, title, kind, only }: {
  businessId: number;
  type: "revenue" | "profit" | "burn" | "growth";
  title: string;
  kind: "line" | "bar";
  /** Keep only datasets whose label matches, so different units never share an axis. */
  only?: (label: string) => boolean;
}) {
  const q = useQuery({ queryKey: ["chart", businessId, type], queryFn: () => businessApi.chart(businessId, type) });
  return (
    <Card>
      <CardHeader title={title} />
      <CardContent>
        {q.isError && q.error instanceof ApiError && q.error.status === 404 ? (
          <p className="text-sm text-muted">Insufficient data for this chart.</p>
        ) : (
          <QueryState query={q} loadingRows={2}>
            {(s) => (
              <SeriesChart series={only ? { ...s, datasets: s.datasets.filter((d) => only(d.label)) } : s} title={title} type={kind}
                takeaway={type === "revenue" ? yearOnYear(s) : undefined} />
            )}
          </QueryState>
        )}
      </CardContent>
    </Card>
  );
}

/** Predictive analytics (FR-9.1–9.5) and charts (FR-10.x). Shows "Not available" for unknown values. */
export function AnalyticsPanel({ businessId, show }: { businessId: number; show?: "financials" | "predictions" }) {
  const a = useQuery({ queryKey: ["analytics", businessId], queryFn: () => businessApi.analytics(businessId) });
  // FR-2.3: startups see burn rate and runway; established businesses see margin and growth instead.
  const established = a.data?.business_type === "established";
  return (
    <div className="space-y-6">
      {show === "predictions" && (
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-md font-semibold text-ink">Prediction (V1)</h2>
          <Badge tone="success">Production</Badge>
          <span className="rounded-full border border-ai px-2 py-0.5 text-xs font-semibold text-ai">Model estimate</span>
        </div>
      )}
      {show === "financials" ? null : a.isPending ? (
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
          {!established && a.data.runway_warning && (
            <p role="alert" className="rounded-md border border-warning/40 bg-warning/5 px-4 py-3 text-sm font-medium text-warning">
              Low runway: {a.data.runway?.toFixed(1)} months, below the {a.data.runway_warning_months}-month warning level.
            </p>
          )}
          <div className={`grid gap-4 sm:grid-cols-2 ${established ? "lg:grid-cols-4" : "lg:grid-cols-5"}`}>
            <Stat label="Success probability" value={formatRatio(a.data.success_prob)} />
            <Stat label="Risk category" value={a.data.risk ? humanize(a.data.risk) : NOT_AVAILABLE} />
            <Stat label="Expected ROI" value={formatPercentage(a.data.expected_roi)} />
            <Stat label="Health score" value={a.data.health_score ?? NOT_AVAILABLE} hint="0 to 100" />
            {!established && (
              <Stat
                label="Runway"
                value={
                  typeof a.data.runway === "number" ? (
                    <span className={a.data.runway_warning ? "text-warning" : undefined}>{a.data.runway.toFixed(1)} months</span>
                  ) : (
                    NOT_AVAILABLE
                  )
                }
                hint={typeof a.data.burn_rate === "number" ? `Burn ${formatCurrency(a.data.burn_rate)}/month` : undefined}
              />
            )}
          </div>
          <div className="space-y-1 text-xs text-muted">
            {!established && a.data.runway_note && <p>Runway: {a.data.runway_note}</p>}
            {a.data.expected_roi_basis && <p>Expected ROI basis: {a.data.expected_roi_basis}</p>}
            {a.data.model_version && (
              <p>
                Model version {a.data.model_version}
                {a.data.model_synthetic ? " (trained on synthetic data)" : " (trained on US SEC filings)"}.
              </p>
            )}
            <p>{a.data.disclaimer ?? "Outputs are estimates for decision support and are not financial advice."}</p>
          </div>
        </>
      )}
      {show !== "predictions" && (
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard businessId={businessId} type="revenue" title="Revenue (PKR)" kind="line" />
        <ChartCard businessId={businessId} type="profit" title="Estimated profit (PKR)" kind="bar" only={(l) => l.includes("PKR")} />
        <ChartCard businessId={businessId} type="profit" title="Profit margin (%)" kind="line" only={(l) => l.includes("%")} />
        <ChartCard businessId={businessId} type="growth" title="Revenue growth (%)" kind="line" />
      </div>
      )}
      {show !== "predictions" && a.data && !established && (
        <>
          <ChartCard businessId={businessId} type="burn" title="Monthly expenses and cash (PKR)" kind="bar" only={(l) => l.includes("PKR")} />
          <ChartCard businessId={businessId} type="burn" title="Runway timeline (months)" kind="line" only={(l) => l.includes("months")} />
        </>
      )}
    </div>
  );
}
