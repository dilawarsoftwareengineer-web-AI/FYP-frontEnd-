"use client";

import { useQuery } from "@tanstack/react-query";
import { jobsApi } from "@/lib/api/endpoints";
import { StatusBadge } from "@/components/shared/misc";
import { formatDateTime, humanize } from "@/lib/utils";

export const JOB_STATUS_LABEL: Record<string, string> = {
  queued: "Pending", running: "Processing", succeeded: "Completed", failed: "Failed", cancelled: "Cancelled",
};
export const JOB_KIND_LABEL: Record<string, string> = {
  verification: "Document verification", report: "Fundability report", tier_recalc: "Tier recalculation",
  analytics_refresh: "Prediction refresh", rank_all: "Ranking refresh", maintenance: "Maintenance", analytics_rollup: "Platform totals",
};

/** Recent background work for the signed-in business; polls while anything is unfinished. */
export function BackgroundActivity() {
  const q = useQuery({
    queryKey: ["jobs", "mine"],
    queryFn: jobsApi.mine,
    refetchInterval: (query) => (query.state.data?.items.some((j) => j.status === "queued" || j.status === "running") ? 3000 : false),
  });
  if (!q.data?.items.length) return null;
  return (
    <section className="rounded-lg border border-border bg-surface p-5" aria-label="Background activity">
      <h2 className="text-md font-semibold text-ink">Background activity</h2>
      <ul className="mt-3 divide-y divide-border">
        {q.data.items.slice(0, 5).map((j) => (
          <li key={j.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
            <span className="text-ink">{JOB_KIND_LABEL[j.kind] ?? humanize(j.kind)}</span>
            <span className="flex items-center gap-3">
              <span className="text-muted">{formatDateTime(j.finished_at ?? j.started_at ?? j.created_at)}</span>
              <StatusBadge dot status={j.status} label={JOB_STATUS_LABEL[j.status]} />
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
