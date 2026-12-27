"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { errorMessage } from "@/lib/api/client";
import { reviewApi, type Check, type ManualCheckInput } from "@/lib/api/verification";
import { ReasonDialog } from "@/components/shared/misc";
import { ErrorState, LoadingBlock } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { VerificationLabels } from "./labels";
import { formatDateTime, humanize } from "@/lib/utils";

const RESULT = {
  pass: ["success", "Passed"],
  flag: ["danger", "Flagged"],
  not_checked: ["neutral", "Not checked"],
  not_applicable: ["neutral", "Not applicable"],
} as const;
const MANUAL = ["registration_secp", "tax_status_fbr"];
const CORRECTABLE = ["name", "owner", "ntn", "address", "account_holder", "tax_year", "registration_no", "bank"];

function evidenceText(evidence: Record<string, unknown>): string {
  return Object.entries(evidence)
    .filter(([, v]) => v !== null && v !== "" && !(Array.isArray(v) && !v.length))
    .map(([k, v]) =>
      Array.isArray(v)
        ? `${humanize(k)}: ${v.map((x) => (typeof x === "object" && x ? Object.values(x).join(", ") : String(x))).join("; ")}`
        : `${humanize(k)}: ${String(v)}`,
    )
    .join(" · ");
}

function ManualDialog({ check, source, loading, onClose, onSave }: {
  check: Check;
  source: string;
  loading: boolean;
  onClose: () => void;
  onSave: (body: ManualCheckInput) => void;
}) {
  const secp = check.code === "registration_secp";
  const [form, setForm] = useState<ManualCheckInput>({ status: "", source_url: source });
  const set = (k: keyof ManualCheckInput) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [k]: e.target.value || undefined }));
  const statuses = secp ? ["active", "inactive", "struck_off", "not_found", "not_applicable"] : ["active", "inactive", "not_found", "not_applicable"];
  return (
    <Dialog
      open
      size="form"
      onClose={onClose}
      title={check.name}
      description={`Look it up yourself on ${secp ? "SECP" : "the FBR Active Taxpayer List"} and record what you find.`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button loading={loading} disabled={!form.status} onClick={() => onSave({ ...form, source_url: form.source_url ?? "" })}>Record result</Button>
        </>
      }
    >
      <div className="space-y-3">
        <a className="text-sm text-primary underline" href={source} target="_blank" rel="noreferrer">Open the official page</a>
        <Select label="What you found" value={form.status} onChange={set("status")} placeholder="Choose a result" options={statuses.map((s) => ({ value: s, label: humanize(s) }))} />
        <Input label="Page you checked" value={form.source_url ?? ""} onChange={set("source_url")} />
        {secp ? (
          <Input label="Registration number shown by SECP" value={form.registration_number ?? ""} onChange={set("registration_number")} />
        ) : (
          <Input label="Date of the Active Taxpayer List" type="date" value={form.list_date ?? ""} onChange={set("list_date")} />
        )}
        <Input label="Note" optional value={form.note ?? ""} onChange={set("note")} />
      </div>
    </Dialog>
  );
}

/** All checks, their evidence, history, decisions and corrections for one business. */
export function ReviewPanel({ businessId, documents }: { businessId: number; documents: { document_id: number; doc_type: string }[] }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["admin", "checks", businessId], queryFn: () => reviewApi.view(businessId) });
  const [manual, setManual] = useState<Check | null>(null);
  const [override, setOverride] = useState<Check | null>(null);
  const [appeal, setAppeal] = useState<"granted" | "upheld" | null>(null);
  const [complaint, setComplaint] = useState(false);
  const [fix, setFix] = useState({ document: "", field: "", value: "" });
  const done = (message: string) => () => {
    toast.success(message);
    setManual(null);
    setOverride(null);
    setAppeal(null);
    setComplaint(false);
    setFix({ document: "", field: "", value: "" });
    qc.invalidateQueries({ queryKey: ["admin"] });
  };
  const onError = (e: unknown) => toast.error(errorMessage(e));
  const record = useMutation({ mutationFn: (body: ManualCheckInput) => reviewApi.manual(businessId, manual!.code, body), onSuccess: done("Result recorded."), onError });
  const overrule = useMutation({ mutationFn: (reason: string) => reviewApi.override(businessId, override!.id, reason), onSuccess: done("Flag overridden."), onError });
  const decide = useMutation({ mutationFn: (response: string) => reviewApi.decideAppeal(businessId, appeal!, response), onSuccess: done("Appeal decided."), onError });
  const report = useMutation({ mutationFn: (note: string) => reviewApi.complaint(businessId, note), onSuccess: done("Complaint recorded."), onError });
  const correct = useMutation({ mutationFn: () => reviewApi.correct(Number(fix.document), fix.field, fix.value), onSuccess: done("Correction saved."), onError });

  if (q.isPending) return <LoadingBlock rows={4} label="Loading checks" />;
  if (q.isError) return <ErrorState title="Could not load the checks" error={q.error} onRetry={() => q.refetch()} />;
  const v = q.data;
  return (
    <div className="space-y-4">
      <ul aria-label="Rule checks" className="divide-y divide-border rounded-lg border border-border">
        {v.checks.map((c) => (
          <li key={c.id} className="space-y-1 px-4 py-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-medium text-ink">{c.name}</p>
              <Badge tone={c.override_reason ? "warning" : RESULT[c.result][0]}>{c.override_reason ? "Flag overridden" : RESULT[c.result][1]}</Badge>
            </div>
            <div className="text-xs wrap-anywhere text-muted">
              <p>{evidenceText(c.evidence)}</p>
              <p>{c.source}</p>
              {c.override_reason && <p className="text-ink">Override reason: {c.override_reason}</p>}
              <p>{c.performed_by ? `Reviewer ${c.performed_by}` : "System"} · {formatDateTime(c.performed_at)}</p>
            </div>
            {(MANUAL.includes(c.code) || (c.result === "flag" && !c.override_reason)) && (
              <div className="flex flex-wrap gap-1 pt-1">
                {MANUAL.includes(c.code) && <Button size="sm" variant="secondary" onClick={() => setManual(c)} aria-label={`Record ${c.name}`}>Record</Button>}
                {c.result === "flag" && !c.override_reason && <Button size="sm" variant="ghost" onClick={() => setOverride(c)} aria-label={`Override ${c.name}`}>Override</Button>}
              </div>
            )}
          </li>
        ))}
      </ul>

      {v.appeal.status && (
        <div className="rounded-lg border border-border p-3 text-sm">
          <p className="font-medium text-ink">Appeal: {humanize(v.appeal.status)}</p>
          <p className="text-muted">{v.appeal.statement}</p>
          {v.appeal.status === "open" && (
            <div className="mt-2 flex gap-2">
              <Button size="sm" variant="secondary" onClick={() => setAppeal("granted")}>Grant appeal</Button>
              <Button size="sm" variant="ghost" onClick={() => setAppeal("upheld")}>Uphold rejection</Button>
            </div>
          )}
        </div>
      )}

      {!!documents.length && (
        <form
          className="grid gap-2 sm:grid-cols-4 sm:items-end"
          onSubmit={(e) => {
            e.preventDefault();
            if (fix.document && fix.field && fix.value.trim()) correct.mutate();
          }}
        >
          <Select label="Correct a value in" value={fix.document} onChange={(e) => setFix({ ...fix, document: e.target.value })} placeholder="Document" options={documents.map((d) => ({ value: String(d.document_id), label: humanize(d.doc_type) }))} />
          <Select label="Field" value={fix.field} onChange={(e) => setFix({ ...fix, field: e.target.value })} placeholder="Field" options={CORRECTABLE.map((f) => ({ value: f, label: humanize(f) }))} />
          <Input label="Correct value" value={fix.value} onChange={(e) => setFix({ ...fix, value: e.target.value })} />
          <Button type="submit" variant="secondary" loading={correct.isPending}>Save correction</Button>
        </form>
      )}
      {!!v.corrections.length && (
        <ul className="text-sm text-muted">
          {v.corrections.map((c, i) => (
            <li key={i}>{humanize(c.field)}: read as “{c.original ?? "nothing"}”, corrected to “{c.corrected}” ({formatDateTime(c.created_at)})</li>
          ))}
        </ul>
      )}
      {(!!v.former_names.length || !!v.directors.length) && (
        <p className="text-sm text-muted">Declared former names: {v.former_names.join(", ") || "none"}. Declared directors: {v.directors.join(", ") || "none"}.</p>
      )}
      <details>
        <summary className="cursor-pointer text-sm font-medium text-ink">Decisions and earlier check results</summary>
        <ul aria-label="Decisions" className="mt-2 divide-y divide-border text-sm">
          {v.decisions.map((d) => (
            <li key={d.id} className="py-2 wrap-anywhere">
              <p className="text-ink"><span className="font-medium">{humanize(d.decision)}</span> · {formatDateTime(d.created_at)}</p>
              <p className="text-muted">Reason: {d.reason}</p>
              {d.note && <p className="text-muted">Note: {d.note}</p>}
              <p className="text-muted">Internal note: {d.internal_note ?? "none"}</p>
            </li>
          ))}
        </ul>
        <ul className="mt-2 text-xs text-muted">
          {v.check_history.map((c) => (
            <li key={c.id}>{formatDateTime(c.performed_at)} · {c.name}: {RESULT[c.result][1]}</li>
          ))}
        </ul>
      </details>
      <VerificationLabels labels={v.labels} />
      <Button size="sm" variant="ghost" onClick={() => setComplaint(true)}>Record a confirmed fraud complaint</Button>

      {manual && <ManualDialog check={manual} source={v.sources[manual.code]} loading={record.isPending} onClose={() => setManual(null)} onSave={(b) => record.mutate(b)} />}
      <ReasonDialog open={!!override} title={override ? `Override: ${override.name}` : ""} description="The flag stays on record with your reason." confirmLabel="Override flag" loading={overrule.isPending} onClose={() => setOverride(null)} onConfirm={(r) => overrule.mutate(r)} />
      <ReasonDialog open={!!appeal} title={appeal === "granted" ? "Grant the appeal" : "Uphold the rejection"} description="The business sees this response." confirmLabel="Confirm" loading={decide.isPending} onClose={() => setAppeal(null)} onConfirm={(r) => decide.mutate(r)} />
      <ReasonDialog open={complaint} title="Record a confirmed fraud complaint" description="Only for a complaint that has been investigated and confirmed. Write at least 10 characters." confirmLabel="Record" destructive loading={report.isPending} onClose={() => setComplaint(false)} onConfirm={(r) => report.mutate(r)} />
    </div>
  );
}
