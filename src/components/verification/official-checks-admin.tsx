"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { trustApi, type AtlLookup, type OfficialCheck } from "@/lib/api/trust";
import { errorMessage } from "@/lib/api/client";
import { QueryState, TableSkeleton } from "@/components/shared/states";
import { StatusBadge } from "@/components/shared/misc";
import { Button } from "@/components/ui/button";
import { fieldClasses, FieldLabel } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { humanize } from "@/lib/utils";
import { Ts2Preview } from "./ts2-preview";

const OUTCOMES = ["confirmed", "mismatch", "ambiguous", "not_found", "unavailable", "requested", "inactive"].map((v) => ({ value: v, label: humanize(v) }));
const today = () => new Date().toISOString().slice(0, 10);

/** What the reviewer saw on the official portal. It is recorded as their review, never as an automatic reply. */
function RecordOutcome({ businessId, check, onDone }: { businessId: number; check: OfficialCheck; onDone: () => void }) {
  const qc = useQueryClient();
  const [outcome, setOutcome] = useState("");
  const [reference, setReference] = useState("");
  const [reason, setReason] = useState("");
  const [identifier, setIdentifier] = useState(false);
  const [name, setName] = useState(false);
  const [observed, setObserved] = useState(today);
  const save = useMutation({
    mutationFn: () => trustApi.recordCheck(businessId, {
      kind: check.kind, revision: check.revision ?? "", outcome, reason, evidence_reference: reference || null,
      identifier_matches: identifier, name_matches: name, observed_at: observed,
    }),
    onSuccess: () => {
      toast.success("Outcome recorded. The business has been told.");
      void qc.invalidateQueries({ queryKey: ["trust", "admin", businessId] });
      onDone();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const id = `check-${check.kind}`;
  return (
    <form className="space-y-2 rounded-md bg-sunken p-3" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
      <Select label="Outcome on the official portal" value={outcome} placeholder="Choose" options={OUTCOMES} onChange={(e) => setOutcome(e.target.value)} />
      <div>
        <FieldLabel htmlFor={`${id}-ref`}>Official reference</FieldLabel>
        <input id={`${id}-ref`} className={fieldClasses} value={reference} onChange={(e) => setReference(e.target.value)} />
      </div>
      <div>
        <FieldLabel htmlFor={`${id}-date`}>Date checked</FieldLabel>
        <input id={`${id}-date`} type="date" max={today()} className={fieldClasses} value={observed} onChange={(e) => setObserved(e.target.value)} />
      </div>
      <label className="flex items-center gap-2 text-sm text-ink"><input type="checkbox" checked={identifier} onChange={(e) => setIdentifier(e.target.checked)} />The identifier matches the official record</label>
      <label className="flex items-center gap-2 text-sm text-ink"><input type="checkbox" checked={name} onChange={(e) => setName(e.target.checked)} />The legal name matches the official record</label>
      <Textarea label="Reason and any difference seen" value={reason} onChange={(e) => setReason(e.target.value)} />
      <div className="flex gap-2">
        <Button type="submit" size="sm" loading={save.isPending} disabled={!outcome || reason.trim().length < 5}>Record outcome</Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDone}>Cancel</Button>
      </div>
    </form>
  );
}

function ExemptionDecision({ businessId, basis }: { businessId: number; basis: string }) {
  const qc = useQueryClient();
  const [reason, setReason] = useState("");
  const [next, setNext] = useState("");
  const decide = useMutation({
    mutationFn: (decision: "approved" | "rejected") => trustApi.decideExemption(businessId, { decision, reason, next_check: next || null }),
    onSuccess: () => {
      toast.success("Exemption decided. The business has been told.");
      void qc.invalidateQueries({ queryKey: ["trust", "admin", businessId] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <div className="space-y-2 rounded-md border border-border p-3">
      <p className="text-sm font-medium text-ink">Tax return exemption requested</p>
      <p className="text-sm text-ink">{basis}</p>
      <Textarea label="Reason for the decision" value={reason} onChange={(e) => setReason(e.target.value)} />
      <div>
        <FieldLabel htmlFor="exemption-next">Check again on (needed to approve)</FieldLabel>
        <input id="exemption-next" type="date" min={today()} className={fieldClasses} value={next} onChange={(e) => setNext(e.target.value)} />
      </div>
      <div className="flex gap-2">
        <Button size="sm" disabled={reason.trim().length < 5 || !next} loading={decide.isPending} onClick={() => decide.mutate("approved")}>Approve exemption</Button>
        <Button size="sm" variant="secondary" disabled={reason.trim().length < 5} onClick={() => decide.mutate("rejected")}>Refuse</Button>
      </div>
    </div>
  );
}

const ATL_TEXT: Record<AtlLookup["status"], string> = {
  MATCHED: "The NTN is on this release.",
  MISMATCHED: "The NTN is on this release under a different name.",
  NOT_FOUND: "The NTN is not on this release. This alone is not a sign of fraud.",
  INCONCLUSIVE: "The imported release is too old to say what is current.",
  PROVIDER_UNAVAILABLE: "No list has been imported.",
  NOT_RUN: "No usable NTN is entered.",
};

function AtlResult({ atl }: { atl: AtlLookup }) {
  return (
    <div className="rounded-lg border border-border px-4 py-3 text-sm">
      <p className="font-medium text-ink">Active Taxpayer List (imported file)</p>
      <p className="text-ink">{ATL_TEXT[atl.status]}</p>
      <p className="text-xs text-muted">{atl.release_date ? `Release dated ${atl.release_date}. ` : ""}Being listed is not proof of NTN registration or that a document is genuine.</p>
      <Link href="/dashboard/admin/atl" className="text-primary hover:underline">Manage list imports</Link>
    </div>
  );
}

export function OfficialChecksAdmin({ businessId }: { businessId: number }) {
  const [open, setOpen] = useState<string | null>(null);
  const q = useQuery({ queryKey: ["trust", "admin", businessId], queryFn: () => trustApi.adminCase(businessId) });
  return (
    <QueryState query={q} loading={<TableSkeleton rows={3} columns={3} label="Loading official checks" />} errorTitle="Could not load official checks">
      {(d) => (
        <div className="space-y-3">
          <p className="text-sm text-muted">TS-2 preview records. They do not change the live badge, score or the checks listed above.</p>
          {!d.preview_enabled && <p className="text-sm text-muted">Recording outcomes needs the TS-2 preview, which is off in this environment.</p>}
          <ul className="divide-y divide-border rounded-lg border border-border">
            {d.checks.map((c) => (
              <li key={c.kind} className="space-y-2 px-4 py-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-ink">{c.name}</p>
                  <StatusBadge status={c.state === "confirmed" ? "verified" : c.state === "mismatch" ? "rejected" : "draft"} label={humanize(c.state)} />
                </div>
                <dl className="grid grid-cols-[auto_1fr] gap-x-3 text-xs">
                  {Object.entries(c.identifiers ?? {}).map(([k, v]) => (
                    <div key={k} className="contents">
                      <dt className="text-muted">{humanize(k)}</dt>
                      <dd className="wrap-anywhere text-ink">{!v ? "Not entered" : k === "legal_form" || k === "taxpayer_type" ? humanize(v) : v}</dd>
                    </div>
                  ))}
                </dl>
                <p className="text-xs text-muted">No automatic check: {c.missing_for_automatic}.</p>
                <div className="flex flex-wrap gap-2">
                  <a href={c.portal_url} target="_blank" rel="noreferrer noopener" className="inline-flex min-h-9 items-center text-primary hover:underline">Open the official website</a>
                  {d.preview_enabled && open !== c.kind && (
                    <Button size="sm" variant="secondary" aria-label={`Record outcome for ${c.name}`} onClick={() => setOpen(c.kind)}>Record outcome</Button>
                  )}
                </div>
                {open === c.kind && <RecordOutcome businessId={businessId} check={c} onDone={() => setOpen(null)} />}
              </li>
            ))}
          </ul>
          {d.atl && <AtlResult atl={d.atl} />}
          {d.exemption?.status === "requested" && <ExemptionDecision businessId={businessId} basis={d.exemption.basis} />}
          {d.assessment && <Ts2Preview result={d.assessment} />}
        </div>
      )}
    </QueryState>
  );
}
