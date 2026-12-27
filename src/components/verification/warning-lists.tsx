"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { errorMessage } from "@/lib/api/client";
import { reviewApi } from "@/lib/api/verification";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { formatDate } from "@/lib/utils";

export function WarningLists() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["admin", "warning-lists"], queryFn: () => reviewApi.warningLists() });
  const load = useMutation({
    mutationFn: (file: File) => reviewApi.importWarnings(file),
    onSuccess: (r) => {
      toast.success(`${r.added} added, ${r.already_present} already listed, ${r.businesses_flagged.length} business(es) flagged.`);
      qc.invalidateQueries({ queryKey: ["admin"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <Card aria-labelledby="warning-lists">
      <CardHeader titleId="warning-lists" title="Warning lists" description="Import only from an official or clearly attributed source. A name match is a flag for review, not a finding." />
      <CardContent className="space-y-2 text-sm">
        <label className="block font-medium text-ink">
          Import CSV with columns entity_name, list_type, source_url, list_date
          <input
            type="file"
            accept=".csv,text/csv"
            className="mt-1 block text-sm"
            disabled={load.isPending}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) load.mutate(file);
              e.target.value = "";
            }}
          />
        </label>
        {q.data?.items.length ? (
          <ul className="text-muted">
            {q.data.items.map((l) => (
              <li key={`${l.list_type}-${l.list_date}-${l.source_url}`}>
                {l.list_type}, {formatDate(l.list_date)}: {l.entries} names (<a className="text-primary underline" href={l.source_url} target="_blank" rel="noreferrer">source</a>)
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted">No list has been imported, so the warning-list check shows “Not checked”.</p>
        )}
      </CardContent>
    </Card>
  );
}
