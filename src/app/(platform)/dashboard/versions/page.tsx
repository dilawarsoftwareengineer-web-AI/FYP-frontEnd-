"use client";

import { Fragment, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, History } from "lucide-react";
import { businessApi } from "@/lib/api/endpoints";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock, TableSkeleton } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn, formatDateTime, humanize } from "@/lib/utils";

const show = (v: unknown) => (v === undefined || v === null || v === "" ? "–" : typeof v === "object" ? JSON.stringify(v) : String(v));

function Snapshot({ versionId, fields }: { versionId: number; fields: string[] | null }) {
  const q = useQuery({ queryKey: ["business", "version", versionId], queryFn: () => businessApi.version(versionId) });
  if (q.isPending) return <LoadingBlock rows={2} label="Loading saved values" />;
  if (q.isError) return <ErrorState title="Could not load this version" error={q.error} onRetry={() => q.refetch()} />;
  const snap = q.data.snapshot ?? {};
  const keys = fields && fields.length ? fields : Object.keys(snap);
  if (keys.length === 0) return <p className="text-sm text-muted">No saved values recorded for this version.</p>;
  return (
    <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[200px_1fr]">
      {keys.map((k) => (
        <Fragment key={k}>
          <dt className="font-medium text-ink-2">{humanize(k)}</dt>
          <dd className="break-words text-ink">{show(snap[k])}</dd>
        </Fragment>
      ))}
    </dl>
  );
}

export default function VersionsPage() {
  const q = useQuery({ queryKey: ["business", "versions"], queryFn: () => businessApi.versions() });
  const [open, setOpen] = useState<number | null>(null);
  return (
    <>
      <PageHeader title="Version history" description="Every saved profile change is recorded and cannot be edited (FR-2.5)." />
      {q.isPending ? (
        <TableSkeleton rows={5} columns={3} label="Loading versions" />
      ) : q.isError ? (
        <ErrorState title="Could not load version history" error={q.error} onRetry={() => q.refetch()} />
      ) : q.data.items.length === 0 ? (
        <EmptyState icon={History} title="No versions yet" description="A version is stored each time you save your profile." />
      ) : (
        <section className="overflow-hidden rounded-lg border border-border bg-surface" aria-labelledby="versions-title">
          <h2 id="versions-title" className="sr-only">Saved versions</h2>
          <div className="hidden grid-cols-[120px_200px_1fr_140px] gap-4 border-b border-border bg-sunken px-5 py-2 text-xs font-medium text-muted md:grid" aria-hidden>
            <span>Version</span>
            <span>Saved</span>
            <span>Changed fields</span>
            <span className="text-right">Details</span>
          </div>
          <ol className="divide-y divide-border">
            {[...q.data.items]
              .sort((a, b) => b.saved_at.localeCompare(a.saved_at))
              .map((v, idx) => {
                const isOpen = open === v.version_id;
                const panelId = `version-${v.version_id}-details`;
                return (
                  <li key={v.version_id}>
                    <div className="grid gap-2 px-4 py-3 sm:px-5 md:grid-cols-[120px_200px_1fr_140px] md:items-center md:gap-4">
                      <div className="flex items-center gap-2">
                        <span className="tabular text-sm font-medium text-ink">Version {v.version_number ?? v.version_id}</span>
                        {idx === 0 && <Badge tone="neutral">Current</Badge>}
                      </div>
                      <span className="tabular text-sm text-ink-2">{formatDateTime(v.saved_at)}</span>
                      <span className="text-sm text-ink-2">
                        {v.changed_fields?.length ? v.changed_fields.map(humanize).join(", ") : <span className="text-muted">Not recorded</span>}
                      </span>
                      <div className="md:text-right">
                        <Button
                          variant="ghost"
                          size="sm"
                          aria-expanded={isOpen}
                          aria-controls={panelId}
                          onClick={() => setOpen(isOpen ? null : v.version_id)}
                        >
                          {isOpen ? "Hide values" : "View values"}
                          <ChevronDown className={cn("size-4 transition-transform", isOpen && "rotate-180")} aria-hidden />
                        </Button>
                      </div>
                    </div>
                    {isOpen && (
                      <div id={panelId} className="border-t border-border bg-sunken/50 px-4 py-4 sm:px-5">
                        <Snapshot versionId={v.version_id} fields={v.changed_fields} />
                      </div>
                    )}
                  </li>
                );
              })}
          </ol>
        </section>
      )}
    </>
  );
}
