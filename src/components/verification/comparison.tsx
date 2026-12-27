import type { DocumentState, FieldComparison } from "@/lib/api/types";
import { StatusBadge, Table, Td } from "@/components/shared/misc";
import { humanize } from "@/lib/utils";

const RESULT_TONE: Record<FieldComparison["result"], string> = {
  match: "verified",
  mismatch: "rejected",
  missing: "draft",
  unreadable: "rejected",
  "needs review": "pending",
};

const STAGE: Record<DocumentState["stage"], string> = {
  queued: "Received, waiting to be read",
  reading: "Reading the document",
  completed: "Read",
  partial: "Partly read",
  unreadable: "Could not be read",
  failed: "Processing failed",
};

const REVIEW: Record<DocumentState["review_state"], string> = {
  not_started: "Review starts after reading",
  matched_automatically: "Matched your details",
  awaiting_admin: "Waiting for an administrator",
  action_required: "Action needed from the business",
  approved: "Approved by an administrator",
  rejected: "Rejected by an administrator",
  resubmission_required: "A new copy was requested",
};

export function stateLine(s: Partial<DocumentState>): string {
  if (!s.stage || !s.review_state) return "";
  if (s.delayed) return "Processing is taking longer than expected. You can run it again.";
  return `${STAGE[s.stage]} · ${REVIEW[s.review_state]}`;
}

export function ComparisonTable({ rows, label }: { rows: FieldComparison[]; label: string }) {
  if (!rows.length) return null;
  return (
    <Table caption={`${label}: profile and document values`} bordered={false} minWidth={0} className="wrap-anywhere" head={["Field and result", "Profile", "Document"]}>
      {rows.map((r) => (
        <tr key={r.field}>
          <Td>
            <span className="block">{r.field}</span>
            <StatusBadge status={RESULT_TONE[r.result]} label={humanize(r.result.replace(" ", "_"))} />
          </Td>
          <Td>{r.profile_value ?? "Not entered"}</Td>
          <Td>{r.document_value ?? "Not read"}</Td>
        </tr>
      ))}
    </Table>
  );
}
