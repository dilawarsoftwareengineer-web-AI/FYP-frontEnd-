"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { KpiGrid, KpiTile, Table, Td } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton, LoadingBlock } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { ChartPanel, yearOnYear } from "@/components/charts/chart";
import { DualModelAssessment } from "@/components/business/dual-model-assessment";
import { V3AssessmentSection } from "@/components/business/v3-assessment";
import { formatCurrency, formatDateTime, formatPercentage, formatRatio, humanize } from "@/lib/utils";

const notFound = (e: unknown) => e instanceof ApiError && e.status === 404;
const noRetry404 = (n: number, e: unknown) => !notFound(e) && n < 2;

function BusinessChart({
  businessId,
  type,
  title,
  kind,
  only,
  takeaway,
  className,
}: {
  businessId: number;
  type: "revenue" | "profit" | "burn" | "growth";
  /** Keep only datasets whose label matches, so different units never share an axis. */
  only?: (label: string) => boolean;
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
      series={q.data ? (only ? { ...q.data, datasets: q.data.datasets.filter((s) => only(s.label)) } : q.data) : null}
      type={kind}
      takeaway={takeaway ?? (type === "revenue" ? yearOnYear(q.data) : undefined)}
      insufficientMessage="Add at least three years of financial records to draw this chart."
    />
  );
}

/** Past estimates; a new row appears only when the inputs or the model change. */
function PredictionHistory({ businessId, latest }: { businessId: number; latest: string | null }) {
  const q = useQuery({ queryKey: ["predictions", businessId, latest], queryFn: () => businessApi.predictions(businessId), retry: noRetry404 });
  const rows = q.data?.items.filter((r) => r.success_prob != null) ?? [];
  if (!rows.length) return null;
  return (
    <section className="rounded-lg border border-border bg-surface p-5">
      <h2 className="mb-3 text-md font-semibold text-ink">Prediction history</h2>
      <Table caption="Prediction history" bordered={false} head={["Date", "Probability", "Risk", "Health score", "Model"]}>
        {rows.slice(0, 10).map((r) => (
          <tr key={r.id}>
            <Td>{formatDateTime(r.computed_at)}</Td>
            <Td numeric>{formatRatio(r.success_prob as number)}</Td>
            <Td>{r.risk ? humanize(r.risk) : "—"}</Td>
            <Td numeric>{r.health_score ?? "—"}</Td>
            <Td>{r.model_version ?? "—"}</Td>
          </tr>
        ))}
      </Table>
    </section>
  );
}

/** Business predictive analytics (spec 4.9). Values the backend cannot compute show "Not available". */
export function BusinessAnalytics({ businessId }: { businessId: number }) {
  const a = useQuery({ queryKey: ["analytics", businessId], queryFn: () => businessApi.analytics(businessId), retry: noRetry404 });
  const d = a.data;
  // FR-2.3: startups see burn rate and runway; established businesses see margin and growth instead.
  const established = d?.business_type === "established";
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-md font-semibold text-ink">Prediction (V1)</h2>
        <Badge tone="success">Production</Badge>
      </div>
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
          {!established && d!.runway_warning && (
            <InlineAlert tone="warning" title="Low runway" role="alert">
              {d!.runway?.toFixed(1)} months left, below the {d!.runway_warning_months}-month warning level.
            </InlineAlert>
          )}
          <KpiGrid cols={4} className={established ? undefined : "xl:grid-cols-5"}>
            <KpiTile label="Success probability" value={d!.success_prob == null ? null : formatRatio(d!.success_prob)} info={d!.model_synthetic ? "Model estimate of the probability of raising funding, from your financial records." : "Estimated chance of raising a further private round within two years, based on how US crowdfunding companies with similar figures fared."} />
            <KpiTile label="Risk category" value={d!.risk ? humanize(d!.risk) : null} />
            <KpiTile label="Expected ROI" value={d!.expected_roi == null ? null : formatPercentage(d!.expected_roi)} hint={d!.expected_roi_basis ?? undefined} />
            <KpiTile label="Health score" value={d!.health_score ?? null} suffix={d!.health_score != null ? "/ 100" : undefined} />
            {!established && (
              <KpiTile
                label="Runway"
                value={
                  typeof d!.runway === "number" ? (
                    <span className={d!.runway_warning ? "text-warning" : undefined}>{d!.runway.toFixed(1)}</span>
                  ) : null
                }
                suffix={typeof d!.runway === "number" ? "months" : undefined}
                hint={typeof d!.burn_rate === "number" ? `Burn ${formatCurrency(d!.burn_rate)} / month` : d!.runway_note ?? "Add monthly expenses and cash balance"}
              />
            )}
          </KpiGrid>
        </>
      )}
      {!!d?.contributions?.length && (
        <section className="rounded-lg border border-border bg-surface p-5">
          <h2 className="text-md font-semibold text-ink">What moved this estimate</h2>
          <p className="mt-1 text-sm text-muted">Change in the probability compared with a typical company in the training data, one input at a time.</p>
          <ul className="mt-3 divide-y divide-border">
            {d.contributions.map((c) => (
              <li key={c.feature} className="flex items-center justify-between gap-3 py-2 text-sm">
                <span className="text-ink">{c.label}</span>
                <span className={`tabular ${c.effect > 0 ? "text-success" : "text-danger"}`}>
                  {c.effect > 0 ? "Raises" : "Lowers"} by {Math.abs(c.effect * 100).toFixed(1)} points
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <PredictionHistory businessId={businessId} latest={d?.computed_at ?? null} />
      <DualModelAssessment businessId={businessId} latest={d?.computed_at ?? null} />
      <V3AssessmentSection businessId={businessId} latest={d?.computed_at ?? null} />
      <div className="grid gap-4 xl:grid-cols-2">
        <BusinessChart businessId={businessId} type="revenue" title="Revenue by year (PKR)" kind="line" />
        <BusinessChart businessId={businessId} type="profit" title="Estimated profit by year (PKR)" kind="bar" only={(l) => l.includes("PKR")} />
        <BusinessChart businessId={businessId} type="profit" title="Profit margin by year (%)" kind="line" only={(l) => l.includes("%")} />
        <BusinessChart businessId={businessId} type="growth" title="Revenue growth by year (%)" kind="line" />
        {d && !established && (
          <>
            <BusinessChart businessId={businessId} type="burn" title="Monthly expenses and cash (PKR)" kind="bar" only={(l) => l.includes("PKR")} />
            <BusinessChart businessId={businessId} type="burn" title="Runway timeline (months)" kind="line" only={(l) => l.includes("months")} />
          </>
        )}
      </div>
      {d && (
        <div className="space-y-1 border-t border-border pt-3 text-xs text-muted">
          {d.runway_note && typeof d.burn_rate === "number" && <p>Runway: {d.runway_note}</p>}
          {d.model_version && (
            <p>
              Method: model version {d.model_version}
              {d.model_synthetic ? " (trained on synthetic data)" : " (trained on US SEC filings, so not specific to Pakistan; risk is relative to how rare further funding is)"}
              {d.computed_at ? `, computed ${formatDateTime(d.computed_at)}` : ""}.
            </p>
          )}
          <p>{d.disclaimer ?? "Outputs are estimates for decision support and are not financial advice."}</p>
        </div>
      )}
    </div>
  );
}
