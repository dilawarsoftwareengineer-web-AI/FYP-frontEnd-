import { humanize } from "@/lib/utils";

export interface CategoryObservation {
  mode: string;
  proposed: "accept" | "review" | "reject" | "no_opinion";
  rules: { version: string; detected: string | null };
  vision: { status: string; model: string; page?: { detected_type: string }; reason?: string } | null;
}

export interface CodeObservation {
  status: "read" | "none_found" | "unavailable";
  items: { source: "qr" | "pdf_link"; kind: "address" | "text"; verdict: string; host: string | null }[];
}

const PROPOSED = { accept: "Looks like the requested document", review: "May be the wrong document", reject: "Wrong document", no_opinion: "Could not tell" };

/** What the software noticed. None of it says a document is genuine. */
export function Observations({ category, codes }: { category?: CategoryObservation | null; codes?: CodeObservation | null }) {
  if (!category && !codes) return null;
  return (
    <dl className="space-y-1 text-xs" aria-label="Automated observations">
      {category && (
        <div>
          <dt className="inline text-muted">Category check: </dt>
          <dd className="inline text-ink">
            {PROPOSED[category.proposed]}
            {category.rules.detected ? ` (text reads as ${humanize(category.rules.detected)})` : ""}.{" "}
            {category.vision == null ? "Image model not used." : category.vision.page ? `Image model: ${humanize(category.vision.page.detected_type.toLowerCase())}.` : `Image model ${humanize(category.vision.status)}.`}
          </dd>
        </div>
      )}
      {codes && (
        <div>
          <dt className="inline text-muted">QR codes and links: </dt>
          <dd className="inline text-ink">
            {codes.status === "none_found" ? "None found. This alone is not a problem." : codes.status === "unavailable" ? "Could not be read."
              : codes.items.map((i) => (i.kind === "text" ? "Text code" : `${i.host ?? "Unreadable address"} (${humanize(i.verdict)})`)).join("; ") + ". Not opened or checked with SECP."}
          </dd>
        </div>
      )}
    </dl>
  );
}
