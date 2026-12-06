"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

const show = (v: unknown) => (v === undefined || v === null || v === "" ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v));

function Snapshot({ versionId, fields }: { versionId: number; fields: string[] | null }) {
  const q = useQuery({ queryKey: ["business", "version", versionId], queryFn: () => businessApi.version(versionId) });
  return (
    <QueryState query={q} loadingRows={1}>
      {(v) => {
        const snap = v.snapshot ?? {};
        const keys = fields && fields.length ? fields : Object.keys(snap);
        return (
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Saved values</caption>
            <thead className="text-xs text-muted"><tr><th className="py-1">Field</th><th>Saved value</th></tr></thead>
            <tbody>
              {keys.map((k) => (
                <tr key={k} className="border-t border-border">
                  <td className="py-1.5 pr-3 font-medium">{humanize(k)}</td>
                  <td className="break-all">{show(snap[k])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        );
      }}
    </QueryState>
  );
}

export default function VersionsPage() {
  const q = useQuery({ queryKey: ["business", "versions"], queryFn: () => businessApi.versions() });
  const [open, setOpen] = useState<number | null>(null);
  return (
    <>
      <PageHeader title="Version History" description="Every saved profile change is recorded and cannot be edited (FR-2.5)." />
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No versions yet" description="A version is stored each time you save your profile." />}>
        {(d) => (
          <ol className="space-y-3">
            {[...d.items].sort((a, b) => b.saved_at.localeCompare(a.saved_at)).map((v) => (
              <li key={v.version_id}>
                <Card>
                  <CardHeader
                    title={`Version ${v.version_number ?? v.version_id}`}
                    description={`${formatDateTime(v.saved_at)}${v.changed_fields?.length ? ` · Changed: ${v.changed_fields.map(humanize).join(", ")}` : ""}`}
                    actions={
                      <Button variant="secondary" size="sm" aria-expanded={open === v.version_id} onClick={() => setOpen(open === v.version_id ? null : v.version_id)}>
                        {open === v.version_id ? "Hide details" : "View details"}
                      </Button>
                    }
                  />
                  {open === v.version_id && (
                    <CardContent>
                      <Snapshot versionId={v.version_id} fields={v.changed_fields} />
                    </CardContent>
                  )}
                </Card>
              </li>
            ))}
          </ol>
        )}
      </QueryState>
    </>
  );
}
