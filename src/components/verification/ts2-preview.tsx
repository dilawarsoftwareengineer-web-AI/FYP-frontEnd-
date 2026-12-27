import type { Ts2Result } from "@/lib/api/trust";
import { Table, Td, VerificationBadge } from "@/components/shared/misc";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { formatDateTime, humanize, NOT_AVAILABLE } from "@/lib/utils";

/** The proposed score beside the live one. It is labelled a preview everywhere it appears. */
export function Ts2Preview({ result }: { result: Ts2Result }) {
  return (
    <Card aria-labelledby="ts2-title">
      <CardHeader
        titleId="ts2-title"
        title="Proposed score (TS-2 preview)"
        description={`Not your live score or badge. Evaluated ${formatDateTime(result.evaluated_at)}.`}
      />
      <CardContent className="space-y-3">
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          <div><dt className="text-muted">Live score</dt><dd className="tabular font-medium text-ink">{result.legacy.trust_score ?? NOT_AVAILABLE}</dd></div>
          <div><dt className="text-muted">Preview score</dt><dd className="tabular font-medium text-ink">{result.published ?? "No number yet"}</dd></div>
          <div><dt className="text-muted">Preview badge</dt><dd><VerificationBadge badge={result.badge} /></dd></div>
          <div><dt className="text-muted">Accepted categories</dt><dd className="tabular text-ink">{result.accepted_count} of 7</dd></div>
        </dl>
        <p className="tabular text-sm text-ink">
          Documents {result.d}/80 · SECP {result.s}/10 · Investor feedback {result.r}/10 · Subtotal {result.subtotal}/100
        </p>
        {result.cap_reason && <p className="text-sm text-ink">{result.cap_reason}.</p>}
        {result.blockers.length > 0 && (
          <div>
            <p className="text-sm font-medium text-ink">Still needed</p>
            <ul className="list-disc pl-5 text-sm text-ink-2">{result.blockers.map((b) => <li key={b}>{b}</li>)}</ul>
          </div>
        )}
        <Table caption="Points by category" bordered={false} minWidth={0} head={["Category and state", "Points"]}>
          {result.documents.map((d) => (
            <tr key={d.doc_type}>
              <Td>
                <span className="block">{d.label}</span>
                <span className="block text-xs text-muted">
                  {humanize(d.state)}{!d.required && d.state !== "exempt" ? " (supplementary)" : ""}{d.note ? `. ${d.note}` : ""}
                </span>
              </Td>
              <Td><span className="tabular whitespace-nowrap">{d.points}/{d.maximum}</span></Td>
            </tr>
          ))}
        </Table>
      </CardContent>
    </Card>
  );
}
