import { CheckCircle2, CircleDashed, Clock, Loader2, UploadCloud, XCircle } from "lucide-react";
import type { DocumentState } from "@/lib/api/types";
import { cn } from "@/lib/utils";

export type ProgressKind = "missing" | "uploading" | "processing" | "review" | "verified" | "rejected";

/** Grey missing, blue uploading, violet processing, amber review, emerald verified, red rejected.
 *  Derived from the server's reading stage and review state only; a step is filled once it happened. */
export function progressKind(doc: Partial<DocumentState> | null | undefined, uploading: boolean): ProgressKind {
  if (uploading) return "uploading";
  if (!doc) return "missing";
  if (doc.review_state === "approved" || doc.review_state === "matched_automatically") return "verified";
  if (doc.review_state === "rejected" || doc.review_state === "resubmission_required" || doc.stage === "unreadable" || doc.stage === "failed") return "rejected";
  if (doc.stage === "queued" || doc.stage === "reading") return "processing";
  return "review";
}

const STYLE = {
  missing: { label: "Not uploaded", icon: CircleDashed, text: "text-muted", bar: "bg-faint", reached: 0 },
  uploading: { label: "Uploading", icon: UploadCloud, text: "text-info", bar: "bg-info", reached: 1 },
  processing: { label: "Reading", icon: Loader2, text: "text-ai", bar: "bg-ai", reached: 2 },
  review: { label: "In review", icon: Clock, text: "text-warning", bar: "bg-warning-fill", reached: 3 },
  verified: { label: "Accepted", icon: CheckCircle2, text: "text-success", bar: "bg-success", reached: 4 },
  rejected: { label: "Needs a new file", icon: XCircle, text: "text-danger", bar: "bg-danger", reached: 4 },
} as const;

const STEPS = ["Upload", "Reading", "Review", "Decision"];

export function DocumentProgress({ kind, percent }: { kind: ProgressKind; percent?: number }) {
  const { label, icon: Icon, text, bar, reached } = STYLE[kind];
  return (
    <div className="space-y-1">
      <p className={cn("flex items-center gap-1.5 text-xs font-semibold", text)}>
        <Icon className={cn("size-4", kind === "processing" && "animate-spin motion-reduce:animate-none")} aria-hidden />
        {label}
        {kind === "uploading" && percent != null && <span className="tabular">{percent}%</span>}
      </p>
      {kind === "uploading" ? (
        <progress className="block h-1.5 w-full accent-[var(--color-info)]" max={100} value={percent ?? 0} aria-label="Upload progress" />
      ) : (
        <div className="grid grid-cols-4 gap-1" role="img" aria-label={`Step ${reached} of 4: ${label}`}>
          {STEPS.map((step, i) => (
            <span key={step}>
              <span className={cn("block h-1.5 rounded-full", i < reached ? bar : "bg-hover")} />
              <span className="mt-0.5 block text-[0.6875rem] text-muted">{step}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
