import type { VerificationStatus } from "@/lib/api/types";
import { Table, Td, VerificationBadge } from "@/components/shared/misc";
import { InlineAlert } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { formatDateTime, humanize, NOT_AVAILABLE } from "@/lib/utils";

const documentsOf = (s: VerificationStatus) =>
  (s.sections ?? []).flatMap((section) => section.items.flatMap((i) => (i.document ? [{ label: i.label, ...i.document }] : [])));

/** The one thing to do next: the owner's blockers first, then what is being waited for. */
export function nextAction(s: VerificationStatus): string {
  const docs = documentsOf(s);
  const again = docs.find((d) => d.review_state === "resubmission_required" || d.review_state === "rejected");
  if (again) return `Upload a new ${again.label}.`;
  const unread = docs.find((d) => d.stage === "unreadable" || d.stage === "failed" || d.delayed);
  if (unread) return `Check ${unread.label}: it has not been read.`;
  if (s.missing?.length) return `Upload: ${s.missing.map((t) => (t === "tax" ? "NTN certificate" : t === "cnic" ? "CNIC front" : "registration certificate")).join(", ")}.`;
  const owner = docs.find((d) => d.review_state === "action_required");
  if (owner) return `${owner.label}: ${owner.findings[0]?.message ?? "complete your profile details."}`;
  if (docs.some((d) => d.stage === "queued" || d.stage === "reading")) return "Wait while your documents are read.";
  const waiting = docs.filter((d) => d.review_state === "awaiting_admin");
  if (waiting.length) return `No action needed. Waiting for an administrator: ${waiting.map((d) => d.label).join(", ")}.`;
  return "Nothing is waiting.";
}

/** Decorative: the number beside it carries the value. */
function ScoreRing({ score }: { score: number }) {
  return (
    <svg viewBox="0 0 36 36" className="size-12 -rotate-90" aria-hidden>
      <circle cx="18" cy="18" r="15" fill="none" strokeWidth="4" className="stroke-hover" />
      <circle cx="18" cy="18" r="15" fill="none" strokeWidth="4" strokeLinecap="round" pathLength="100" strokeDasharray={`${Math.max(0, Math.min(100, score))} 100`} className="stroke-primary" />
    </svg>
  );
}

/** Document progress, badge and Trust Score are three separate results. */
export function AssessmentSummary({ status: s }: { status: VerificationStatus }) {
  const docs = documentsOf(s);
  const total = s.sections?.length ?? 0;
  const uploaded = s.sections?.filter((x) => x.items.some((i) => i.document)).length ?? 0;
  const met = docs.filter((d) => d.review_state === "approved" || d.review_state === "matched_automatically").length;
  const waiting = docs.filter((d) => d.review_state === "awaiting_admin").length;
  return (
    <div className="space-y-3">
      <dl className="grid gap-3 rounded-lg border border-border bg-surface p-4 sm:grid-cols-3 sm:p-5">
        <div>
          <dt className="text-xs text-muted">Document progress</dt>
          <dd className="tabular text-sm text-ink">{uploaded} of {total} categories uploaded</dd>
          <dd className="tabular text-xs text-muted">{met} file(s) accepted · {waiting} waiting for review</dd>
        </div>
        <div>
          <dt className="text-xs text-muted">Verification badge</dt>
          <dd className="mt-1"><VerificationBadge badge={s.badge} /></dd>
          {s.badge === "verified" && waiting > 0 && <dd className="text-xs text-muted">Verified on the three scored documents. {waiting} other file(s) still wait for review.</dd>}
        </div>
        <div>
          <dt className="text-xs text-muted">Trust Score{s.business_name ? ` for ${s.business_name}` : ""}</dt>
          <dd className="flex items-center gap-2 text-sm text-ink">
            {s.trust_score != null && <ScoreRing score={s.trust_score} />}
            <span><span className="tabular text-md font-semibold">{s.trust_score ?? NOT_AVAILABLE}</span>{s.trust_score != null && <span className="text-muted"> / 100</span>}</span>
          </dd>
          {s.assessment && <dd className="text-xs text-muted">Calculated {formatDateTime(s.assessment.calculated_at)}</dd>}
        </div>
      </dl>
      <InlineAlert tone="info" title={`Next: ${nextAction(s)}`} />
      {s.under_review && <InlineAlert tone="info" title="A check flagged this submission, so the badge stays Pending until an administrator decides." />}
      <p className="text-xs text-muted">Verification is based on the documents only. It is not confirmed with FBR, SECP, NADRA or a bank, and the score is not a guarantee of authenticity, financial health or funding.</p>
    </div>
  );
}

export function ScoreBreakdown({ status: s }: { status: VerificationStatus }) {
  const a = s.assessment;
  return (
    <Card aria-labelledby="score-title">
      <CardHeader titleId="score-title" title="How my Trust Score was calculated" />
      <CardContent className="space-y-3">
        {!a ? (
          <p className="text-sm text-muted">No score has been calculated yet. Upload the registration certificate, NTN certificate and CNIC front.</p>
        ) : (
          <>
            <p className="text-sm text-ink">{a.formula} = <span className="tabular font-semibold">{a.score}</span>. The badge needs at least {a.threshold} and all {a.required_readable} scored documents readable{a.held_for_review ? ", and no open flag" : ""}.</p>
            <Table caption="Trust Score factors" bordered={false} head={["Factor", "Value", "Weight", "Points"]}>
              {a.factors.map((f) => (
                <tr key={f.key}>
                  <Td>{f.key}: {f.label}</Td>
                  <Td>{f.value == null ? NOT_AVAILABLE : f.value.toFixed(2)}</Td>
                  <Td>{f.weight}</Td>
                  <Td>{f.points ?? NOT_AVAILABLE}</Td>
                </tr>
              ))}
            </Table>
            <ul className="space-y-1 text-sm text-ink-2">
              {a.documents.map((d) => (
                <li key={d.doc_type}>
                  <span className="font-medium text-ink">{d.label}:</span>{" "}
                  {!d.uploaded ? "not uploaded" : !d.readable ? "uploaded but not read" : Object.entries(d.similarities).map(([k, v]) => `${humanize(k)} ${Math.round(v * 100)}% similar`).join(", ") || "read, no comparable field"}
                </li>
              ))}
            </ul>
            <p className="text-xs text-muted">The other four categories are supporting evidence. Uploading them does not change the score.</p>
          </>
        )}
        {!!s.score_history?.length && (
          <Table caption="Score history" bordered={false} head={["When", "Score", "Badge", "Cause"]}>
            {s.score_history.map((h, i) => (
              <tr key={i}>
                <Td>{formatDateTime(h.created_at)}</Td>
                <Td>{h.score ?? NOT_AVAILABLE}</Td>
                <Td>{humanize(h.badge)}</Td>
                <Td>{h.source === "computed" ? "Documents read" : h.source === "override" ? `Administrator decision: ${h.reason}` : `New copy requested: ${h.reason}`}</Td>
              </tr>
            ))}
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
