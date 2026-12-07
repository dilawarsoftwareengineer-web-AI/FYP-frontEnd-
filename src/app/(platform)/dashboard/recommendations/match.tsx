import type { Recommendation } from "@/lib/api/types";
import { formatRatio } from "@/lib/utils";

/** Plain-text explanations, max 4 (spec 4.4). */
export function reasonsOf(r: Recommendation): string[] {
  const raw = Array.isArray(r.explanation) ? r.explanation : r.explanation ? [r.explanation] : [];
  return raw.filter(Boolean).slice(0, 4);
}

/** Match shown as text + 48px thin bar. `score` is a 0..1 ratio. */
export function MatchBar({ score }: { score: number | null | undefined }) {
  const known = typeof score === "number" && Number.isFinite(score);
  const pct = known ? Math.max(0, Math.min(100, score <= 1 ? score * 100 : score)) : 0;
  return (
    <div className="flex items-center gap-2">
      <span className="tabular text-sm text-ink">
        <span className="text-muted">Match </span>
        <span className="font-semibold">{formatRatio(score)}</span>
      </span>
      {known && (
        <span className="h-1 w-12 overflow-hidden rounded-full bg-hover" aria-hidden>
          <span className="block h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
        </span>
      )}
    </div>
  );
}

export function MatchReasons({ reasons }: { reasons: string[] }) {
  if (reasons.length === 0) return null;
  return (
    <p className="mt-2 text-sm text-ink-2">
      <span className="text-muted">Why: </span>
      {reasons.join(" · ")}
    </p>
  );
}
