"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminExtraApi } from "@/lib/api/endpoints";
import { CompactSelect, PageHeader, Table, Td } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, LoadingBlock } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AssessmentView, FINAL_LABEL } from "@/components/business/dual-model-assessment";
import { formatDateTime, formatRatio } from "@/lib/utils";

const STATUSES = [{ value: "", label: "All results" }, ...Object.entries(FINAL_LABEL).map(([value, label]) => ({ value, label }))];

export default function AdminModelsPage() {
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  const models = useQuery({ queryKey: ["admin", "models"], queryFn: adminExtraApi.models });
  const log = useQuery({ queryKey: ["admin", "model-comparisons", status], queryFn: () => adminExtraApi.modelComparisons(status || undefined) });
  const rows = log.data?.items ?? [];
  const selected = rows.find((r) => r.id === open);
  return (
    <>
      <PageHeader
        title="Prediction models"
        meta="The production and experimental models, and every stored comparison."
        actions={<CompactSelect label="Result" value={status} onChange={(v) => { setStatus(v); setOpen(null); }} options={STATUSES} />}
      />
      {models.isPending ? (
        <LoadingBlock rows={4} label="Loading model information" />
      ) : models.isError ? (
        <ErrorState title="Could not load model information" error={models.error} onRetry={() => models.refetch()} />
      ) : (
        <div className="mb-4 space-y-3">
          {models.data.serving_analytics !== models.data.primary && (
            <InlineAlert tone="warning" title="Analytics is not serving the production model" role="alert">
              ML_MODEL_VERSION is set to {models.data.serving_analytics}. Remove it to serve {models.data.primary}.
            </InlineAlert>
          )}
          <InlineAlert tone="info" title={`Compatibility: ${models.data.compatibility.level}`}>
            {models.data.compatibility.reasons.join(" ")}
          </InlineAlert>
          <div className="grid gap-3 lg:grid-cols-2">
            {models.data.models.map((m) => (
              <section key={m.version} className="space-y-1 rounded-lg border border-border bg-surface p-4 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-semibold text-ink">{m.name} ({m.version})</h2>
                  <Badge tone={m.file_unchanged ? "success" : "danger"}>{m.file_unchanged ? "File unchanged" : m.file_present ? "File changed" : "File missing"}</Badge>
                </div>
                <p className="text-muted">{m.status === "production" ? "Production" : "Experimental"}. Predicts: {m.outcome_text}.</p>
                <p className="text-muted">Data: {m.dataset ?? "—"}</p>
                <p className="text-muted">Inputs: {m.features?.join(", ") ?? "—"}</p>
                <p className="tabular text-muted">Test ROC-AUC {m.test?.roc_auc ?? "—"}, F1 {m.test?.f1 ?? "—"}</p>
              </section>
            ))}
          </div>
        </div>
      )}
      <h2 className="mb-2 text-md font-semibold text-ink">Comparison log</h2>
      {log.isPending ? (
        <LoadingBlock rows={4} label="Loading comparisons" />
      ) : log.isError ? (
        <ErrorState title="Could not load the comparison log" error={log.error} onRetry={() => log.refetch()} />
      ) : !rows.length ? (
        <EmptyState title="No comparisons" description="A row is added when a business assessment is run with new inputs." />
      ) : (
        <Table caption="Comparison log" head={["Date", "Business", "v1", "v2", "Assessment", "Problems", ""]}>
          {rows.map((r) => (
            <tr key={r.id}>
              <Td>{formatDateTime(r.computed_at)}</Td>
              <Td numeric>#{r.business_id}</Td>
              <Td numeric>{r.v1_probability == null ? "—" : formatRatio(r.v1_probability)}</Td>
              <Td numeric>{r.v2_probability == null ? "—" : formatRatio(r.v2_probability)}</Td>
              <Td>{FINAL_LABEL[r.final_status] ?? r.final_status}</Td>
              <Td className="text-muted">
                {[r.result.v1, r.result.v2].filter((m) => m.status !== "ok").map((m) => `${m.version}: ${m.reason}${m.error_type ? ` (${m.error_type})` : ""}`).join(" ") || "—"}
              </Td>
              <Td>
                <Button size="sm" variant="ghost" aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? null : r.id)}>
                  {open === r.id ? "Hide" : "Details"}
                </Button>
              </Td>
            </tr>
          ))}
        </Table>
      )}
      {selected && (
        <section className="mt-4 rounded-lg border border-border bg-surface p-5" aria-label={`Comparison for business ${selected.business_id}`}>
          <AssessmentView a={selected.result} />
        </section>
      )}
    </>
  );
}
