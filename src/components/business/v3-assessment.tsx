"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import type { V3Assessment } from "@/lib/api/types";
import { Table, Td } from "@/components/shared/misc";
import { ErrorState, InlineAlert, LoadingBlock } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatCurrency, formatDateTime, humanize } from "@/lib/utils";

const TONE: Record<V3Assessment["overall"]["category"], "info" | "warning"> = {
  strong_evidence: "info",
  promising_needs_verification: "info",
  insufficient_evidence: "warning",
  elevated_risk: "warning",
  unable_to_assess: "warning",
};
const ANOMALY: Record<string, string> = {
  typical: "Ratios are within the usual range of Pakistani listed companies.",
  unusual: "Ratios are unusual compared with Pakistani listed companies. A person should check them; this is not a fraud finding.",
};

function List({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div>
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-muted">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function Result({ a }: { a: V3Assessment }) {
  const { overall, business_credibility: credibility, document_reliability: documents } = a;
  const statement = documents.statement;
  const figures = Object.entries(statement?.figures ?? {});
  return (
    <div className="space-y-3">
      <InlineAlert tone={TONE[overall.category]} title={`Overall: ${overall.label}`} role="status">
        {overall.explanation} Confidence: {overall.confidence}.
      </InlineAlert>
      <List title="Strengths" items={overall.strengths} />
      <List title="Risks to check" items={[...overall.risks, ...credibility.declared_vs_statement.to_check.map((c) => c.message)]} />
      <List title="Missing information" items={overall.missing} />
      <dl className="grid gap-3 md:grid-cols-3">
        {[
          ["Business credibility", `${ANOMALY[credibility.anomaly.status] ?? credibility.anomaly.reason} ${credibility.fraud}`],
          ["Funding potential", a.funding_potential.explanation],
          ["Document reliability", documents.summary],
        ].map(([title, text]) => (
          <div key={title} className="rounded-lg border border-border p-3">
            <dt className="text-sm font-semibold text-ink">{title}</dt>
            <dd className="mt-1 text-sm text-muted">{text}</dd>
          </div>
        ))}
      </dl>
      {statement && !!figures.length && (
        <Table caption={`Figures read from ${statement.filename}`} head={["Figure", `${statement.fiscal_year}`, `${statement.fiscal_year - 1}`, "Page", "Confidence"]}>
          {figures.map(([name, f]) => (
            <tr key={name}>
              <Td>{humanize(name)}</Td>
              <Td numeric>{formatCurrency(f.value)}</Td>
              <Td numeric>{formatCurrency(f.previous)}</Td>
              <Td numeric>{f.page}</Td>
              <Td>{f.confidence}</Td>
            </tr>
          ))}
        </Table>
      )}
      <p className="text-xs text-muted">{a.disclaimer}</p>
    </div>
  );
}

export function V3AssessmentSection({ businessId, latest }: { businessId: number; latest: string | null }) {
  const client = useQueryClient();
  const key = ["v3-assessment", businessId, latest];
  const q = useQuery({ queryKey: key, queryFn: () => businessApi.v3Assessment(businessId), retry: 1 });
  const history = useQuery({
    queryKey: ["v3-assessments", businessId, q.data?.id ?? null],
    queryFn: () => businessApi.v3Assessments(businessId),
    enabled: !!q.data,
  });
  const [file, setFile] = useState<File | null>(null);
  const [year, setYear] = useState(String(new Date().getFullYear() - 1));
  const upload = useMutation({
    mutationFn: () => businessApi.v3Upload(businessId, Number(year), file as File),
    onSuccess: (data) => client.setQueryData(key, data),
  });
  const rows = history.data?.items ?? [];
  return (
    <section className="space-y-3 rounded-lg border border-border bg-surface p-5" aria-label="Experimental business assessment">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-md font-semibold text-ink">Business assessment (V3, experimental)</h2>
          <Badge tone="warning">Experimental</Badge>
        </div>
        <p className="mt-1 text-sm text-muted">
          Built on Pakistani data. Upload a financial statement PDF to compare it with your declared figures. The file is read and not
          kept; the figures found are saved. Your Trust Score, tier and the models above do not change.
        </p>
      </div>
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (file) upload.mutate();
        }}
      >
        <Input label="Financial statement (PDF)" type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <Input label="Financial year it ends in" type="number" min={2000} value={year} onChange={(e) => setYear(e.target.value)} />
        <Button type="submit" disabled={!file || !year || upload.isPending}>
          {upload.isPending ? "Reading…" : "Read statement"}
        </Button>
      </form>
      {upload.isError && <ErrorState title="Could not read the statement" error={upload.error} />}
      {q.isPending ? (
        <LoadingBlock rows={4} label="Building the assessment" />
      ) : q.isError ? (
        <ErrorState title="Could not build the assessment" error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <Result a={q.data} />
      )}
      {!!rows.length && (
        <details>
          <summary className="cursor-pointer text-sm font-medium text-ink">V3 history ({rows.length})</summary>
          <Table caption="V3 assessment history" bordered={false} head={["Date", "Overall", "Confidence", "Statement"]}>
            {rows.slice(0, 10).map((r) => (
              <tr key={r.id}>
                <Td>{formatDateTime(r.computed_at)}</Td>
                <Td>{r.label}</Td>
                <Td>{r.confidence}</Td>
                <Td>{r.statement ?? "—"}</Td>
              </tr>
            ))}
          </Table>
        </details>
      )}
    </section>
  );
}
