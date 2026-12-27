"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import type { Assessment, ModelResult } from "@/lib/api/types";
import { Table, Td } from "@/components/shared/misc";
import { ErrorState, InlineAlert, LoadingBlock } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { formatDateTime, formatRatio } from "@/lib/utils";

export const FINAL_LABEL: Record<string, string> = {
  agreement: "Models agree",
  disagreement: "Model disagreement",
  not_comparable: "Not comparable",
  experimental_unavailable: "Experimental result unavailable",
  primary_unavailable: "Production result unavailable",
};
const COMPATIBILITY: Record<string, string> = {
  full: "Same outcome: results and probabilities are compared",
  partial: "Same outcome: results are compared, probabilities are not",
  incompatible: "Different outcomes: results are not compared",
};

function ModelCard({ model }: { model: ModelResult }) {
  const production = model.model_status === "production";
  const metric = (v: number | null | undefined) => (v == null ? "—" : v.toFixed(2));
  return (
    <article className="flex flex-col gap-2 rounded-lg border border-border p-4" aria-label={`${model.version} result`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-ink">
          {model.name} ({model.version})
        </h3>
        <Badge tone={production ? "success" : "warning"}>{production ? "Production" : "Experimental"}</Badge>
      </div>
      <p className="text-xs text-muted">Predicts: {model.outcome}.</p>
      {model.status === "ok" ? (
        <>
          <p className="text-md font-semibold text-ink">{model.result}</p>
          <p className="tabular text-sm text-muted">
            Model probability {formatRatio(model.probability as number)}; counted as yes from {formatRatio(model.threshold as number)}.
          </p>
          {model.predicted_at && <p className="text-xs text-muted">Computed {formatDateTime(model.predicted_at)}</p>}
        </>
      ) : (
        <p className="text-sm text-warning">Unavailable: {model.reason}</p>
      )}
      {!!model.factors.length && (
        <ul className="text-sm text-ink">
          {model.factors.slice(0, 3).map((f) => (
            <li key={f.feature}>
              {f.label} {f.effect > 0 ? "raises" : "lowers"} it by {Math.abs(f.effect * 100).toFixed(1)} points
            </li>
          ))}
        </ul>
      )}
      <ul className="mt-auto space-y-1 border-t border-border pt-2 text-xs text-muted">
        {model.status === "ok" && (
          <li>
            Test results for the whole model, not the certainty of this prediction: ROC-AUC {metric(model.evaluation.roc_auc)}, F1{" "}
            {metric(model.evaluation.f1)}
            {model.evaluation.synthetic ? " (on synthetic data)" : ""}.
          </li>
        )}
        {model.limitations.map((l) => (
          <li key={l}>{l}</li>
        ))}
        {!!model.missing.length && <li>Not provided: {model.missing.join(", ")}.</li>}
        {!!model.defaulted.length && <li>Filled with defaults: {model.defaulted.join(", ")}.</li>}
        {model.warnings.map((w) => (
          <li key={w}>{w}</li>
        ))}
      </ul>
    </article>
  );
}

/** Both results, how they compare and the final assessment. Used by the business and admin screens. */
export function AssessmentView({ a }: { a: Assessment }) {
  const p = a.probability_comparison;
  return (
    <div className="space-y-3">
      <InlineAlert tone={a.final.status === "agreement" ? "info" : "warning"} title={`Final assessment: ${FINAL_LABEL[a.final.status] ?? a.final.status}`} role="status">
        {a.final.primary_result ? `Primary (production) result: ${a.final.primary_result}. ` : ""}
        {a.final.explanation}
      </InlineAlert>
      <div className="grid gap-3 lg:grid-cols-2">
        <ModelCard model={a.v1} />
        <ModelCard model={a.v2} />
      </div>
      <div className="text-sm text-muted">
        <p className="text-ink">{COMPATIBILITY[a.compatibility.level]}.</p>
        {a.compatibility.reasons.map((r) => (
          <p key={r}>{r}</p>
        ))}
        <p>
          {p.shown
            ? `Probabilities: ${formatRatio(p.v1 as number)} and ${formatRatio(p.v2 as number)}, a difference of ${((p.difference as number) * 100).toFixed(1)} points.`
            : p.reason}
        </p>
      </div>
      <p className="text-xs text-muted">{a.disclaimer}</p>
    </div>
  );
}

export function DualModelAssessment({ businessId, latest }: { businessId: number; latest: string | null }) {
  const q = useQuery({
    queryKey: ["assessment", businessId, latest],
    queryFn: () => businessApi.assessment(businessId),
    retry: (n, e) => !(e instanceof ApiError && (e.status === 404 || e.status === 503)) && n < 2,
  });
  const history = useQuery({
    queryKey: ["assessments", businessId, q.data?.id ?? null],
    queryFn: () => businessApi.assessments(businessId),
    enabled: q.data?.status === "ok",
  });
  if (q.data?.status === "insufficient_data") return null;
  const rows = history.data?.items ?? [];
  return (
    <section className="space-y-3 rounded-lg border border-border bg-surface p-5" aria-label="Dual-model prediction">
      <div>
        <h2 className="text-md font-semibold text-ink">Dual-model prediction</h2>
        <p className="mt-1 text-sm text-muted">Two separate models look at your figures. Neither changes your Trust Score.</p>
      </div>
      {q.isPending ? (
        <LoadingBlock rows={4} label="Running both models" />
      ) : q.isError ? (
        <ErrorState title="Could not run the assessment" error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <AssessmentView a={q.data} />
      )}
      {!!rows.length && (
        <details>
          <summary className="cursor-pointer text-sm font-medium text-ink">Assessment history ({rows.length})</summary>
          <Table caption="Assessment history" bordered={false} head={["Date", "v1 probability", "v2 probability", "Assessment"]}>
            {rows.slice(0, 10).map((r) => (
              <tr key={r.id}>
                <Td>{formatDateTime(r.computed_at)}</Td>
                <Td numeric>{r.v1_probability == null ? "—" : formatRatio(r.v1_probability)}</Td>
                <Td numeric>{r.v2_probability == null ? "—" : formatRatio(r.v2_probability)}</Td>
                <Td>{FINAL_LABEL[r.final_status] ?? r.final_status}</Td>
              </tr>
            ))}
          </Table>
        </details>
      )}
    </section>
  );
}
