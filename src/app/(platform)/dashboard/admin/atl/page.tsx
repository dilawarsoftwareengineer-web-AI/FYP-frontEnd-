"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { trustApi, type AtlSnapshot } from "@/lib/api/trust";
import { errorMessage } from "@/lib/api/client";
import { PageHeader, StatusBadge } from "@/components/shared/misc";
import { EmptyState, QueryState, TableSkeleton } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { fieldClasses, FieldLabel } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { formatDateTime } from "@/lib/utils";

const KEY = ["admin", "atl"];
const today = () => new Date().toISOString().slice(0, 10);

function ImportForm() {
  const qc = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [release, setRelease] = useState("");
  const [note, setNote] = useState("");
  const send = useMutation({
    mutationFn: () => {
      const form = new FormData();
      form.set("file", file as File);
      form.set("release_date", release);
      form.set("acquisition_note", note);
      return trustApi.atlImport(form);
    },
    onSuccess: (s) => {
      toast.success(`${s.rows} rows staged. Check the summary, then activate.`);
      void qc.invalidateQueries({ queryKey: KEY });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <form className="space-y-3 rounded-lg border border-border bg-surface p-4" aria-label="Import a list file" onSubmit={(e) => { e.preventDefault(); send.mutate(); }}>
      <div>
        <FieldLabel htmlFor="atl-file">CSV file with an NTN column (up to 20 MB)</FieldLabel>
        <input id="atl-file" type="file" accept=".csv,text/csv" className={fieldClasses} onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </div>
      <div>
        <FieldLabel htmlFor="atl-date">Release date printed by FBR</FieldLabel>
        <input id="atl-date" type="date" max={today()} className={fieldClasses} value={release} onChange={(e) => setRelease(e.target.value)} />
      </div>
      <Textarea label="Where and how you got this file" value={note} onChange={(e) => setNote(e.target.value)} />
      <Button type="submit" size="sm" loading={send.isPending} disabled={!file || !release || note.trim().length < 10}>Stage file</Button>
    </form>
  );
}

function Release({ s }: { s: AtlSnapshot }) {
  const qc = useQueryClient();
  const [review, setReview] = useState("");
  const [older, setOlder] = useState(false);
  const done = () => void qc.invalidateQueries({ queryKey: KEY });
  const activate = useMutation({
    mutationFn: () => trustApi.atlActivate(s.id, { provenance_review: review, allow_regression: older }),
    onSuccess: () => { toast.success("This release is now in use."); done(); },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const discard = useMutation({
    mutationFn: () => trustApi.atlDiscard(s.id),
    onSuccess: () => { toast.success("Release removed."); done(); },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const rejected = Object.values(s.summary.rejected ?? {}).reduce((a, b) => a + b, 0);
  return (
    <li className="space-y-2 px-4 py-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium text-ink">Release dated {s.release_date}</p>
        <StatusBadge status={s.status === "active" ? "verified" : "draft"} label={s.status === "active" ? "In use" : s.status === "staged" ? "Waiting for review" : "Retired"} />
      </div>
      <p className="text-muted">{s.rows} rows, {rejected} unreadable, {s.summary.conflicting_duplicates ?? 0} conflicting duplicates. Imported {formatDateTime(s.imported_at)}.</p>
      <p className="wrap-anywhere text-ink">{s.acquisition_note}</p>
      {s.status !== "active" && (
        <div className="space-y-2">
          <Textarea label="How you checked that the file is genuine" value={review} onChange={(e) => setReview(e.target.value)} />
          <label className="flex items-center gap-2 text-ink"><input type="checkbox" checked={older} onChange={(e) => setOlder(e.target.checked)} />Use it even if it is older or much smaller than the current one</label>
          <div className="flex gap-2">
            <Button size="sm" loading={activate.isPending} disabled={review.trim().length < 10} onClick={() => activate.mutate()}>{s.status === "retired" ? "Roll back to this" : "Activate"}</Button>
            <Button size="sm" variant="ghost" loading={discard.isPending} onClick={() => discard.mutate()}>Remove</Button>
          </div>
        </div>
      )}
    </li>
  );
}

export default function AtlPage() {
  const q = useQuery({ queryKey: KEY, queryFn: trustApi.atl });
  return (
    <>
      <PageHeader title="Taxpayer list" meta="FBR's Active Taxpayer List, imported from a file you downloaded. Nothing is fetched automatically." />
      <QueryState query={q} loading={<TableSkeleton rows={3} columns={3} label="Loading releases" />} errorTitle="Could not load releases">
        {(d) => (
          <div className="space-y-4">
            <p className="text-sm text-ink" role="status">
              {d.active_age_days == null ? "No release is in use." : `The release in use is ${d.active_age_days} days old.${d.stale ? ` It is over the ${d.max_age_days}-day limit, so results are inconclusive.` : ""}`}{" "}
              <a href={d.official_download} target="_blank" rel="noreferrer noopener" className="text-primary hover:underline">Official download page</a>
            </p>
            {d.mode === "off" ? <p className="text-sm text-muted">Importing is switched off in this environment.</p> : <ImportForm />}
            {d.items.length === 0 ? (
              <EmptyState title="No releases yet" description="Import a file to check NTNs against it." />
            ) : (
              <ul className="divide-y divide-border rounded-lg border border-border bg-surface">{d.items.map((s) => <Release key={s.id} s={s} />)}</ul>
            )}
          </div>
        )}
      </QueryState>
    </>
  );
}
