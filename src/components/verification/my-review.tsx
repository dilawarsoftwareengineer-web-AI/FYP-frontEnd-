"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { errorMessage } from "@/lib/api/client";
import { reviewApi, type MyReview } from "@/lib/api/verification";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { VerificationLabels } from "./labels";
import { formatDateTime, humanize } from "@/lib/utils";

const lines = (text: string) => text.split("\n").map((s) => s.trim()).filter(Boolean);

function Declarations({ data, onSaved }: { data: MyReview; onSaved: (d: MyReview) => void }) {
  const [former, setFormer] = useState(data.former_names.join("\n"));
  const [directors, setDirectors] = useState(data.directors.join("\n"));
  const save = useMutation({
    mutationFn: () => reviewApi.declare(lines(former), lines(directors)),
    onSuccess: (d) => {
      toast.success("Names saved.");
      onSaved(d);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <form
      className="grid gap-3 sm:grid-cols-2"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <Textarea label="Former business names (one per line)" value={former} onChange={(e) => setFormer(e.target.value)} />
      <Textarea label="Directors (one per line)" value={directors} onChange={(e) => setDirectors(e.target.value)} />
      <Button type="submit" size="sm" variant="secondary" loading={save.isPending} className="justify-self-start">Save names</Button>
    </form>
  );
}

/** What the owner has to fix, the decisions addressed to them, the two labels and the single appeal. */
export function MyVerificationReview() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["verification", "review"], queryFn: () => reviewApi.mine(), retry: 1 });
  const [statement, setStatement] = useState("");
  const update = (d: MyReview) => {
    qc.setQueryData(["verification", "review"], d);
    qc.invalidateQueries({ queryKey: ["verification", "status"] });
  };
  const appeal = useMutation({
    mutationFn: () => reviewApi.appeal(statement.trim()),
    onSuccess: (d) => {
      toast.success("Appeal sent.");
      update(d);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const data = q.data;
  if (!data) return null;
  const a = data.appeal;
  return (
    <Card aria-labelledby="my-review">
      <CardHeader titleId="my-review" title="Review and next steps" />
      <CardContent className="space-y-4">
        {data.to_fix.length ? (
          <div>
            <h3 className="text-sm font-semibold text-ink">What needs attention</h3>
            <ul className="mt-1 list-disc pl-5 text-sm text-ink">
              {data.to_fix.map((f) => (
                <li key={f.code}>{f.message}</li>
              ))}
            </ul>
          </div>
        ) : (
          <p className="text-sm text-muted">No check is asking you to change anything.</p>
        )}
        {!!data.decisions.length && (
          <div>
            <h3 className="text-sm font-semibold text-ink">Reviewer decisions</h3>
            <ul className="mt-1 space-y-1 text-sm text-muted">
              {data.decisions.map((d) => (
                <li key={d.id}>
                  <span className="text-ink">{humanize(d.decision)}: {d.reason}.</span> {d.note} ({formatDateTime(d.created_at)})
                </li>
              ))}
            </ul>
          </div>
        )}
        {a.status && <p className="text-sm text-ink">Your appeal: {humanize(a.status)}. {a.response}</p>}
        {a.needs_new_evidence && <p className="text-sm text-ink">You can appeal this rejection once. Upload new evidence first.</p>}
        {a.can_appeal && (
          <form
            className="space-y-2"
            onSubmit={(e) => {
              e.preventDefault();
              appeal.mutate();
            }}
          >
            <Textarea label="Appeal (you can do this once; at least 20 characters)" value={statement} onChange={(e) => setStatement(e.target.value)} />
            <Button type="submit" size="sm" loading={appeal.isPending} disabled={statement.trim().length < 20}>Send appeal</Button>
          </form>
        )}
        <Declarations key={`${data.former_names.join()}|${data.directors.join()}`} data={data} onSaved={update} />
        <VerificationLabels labels={data.labels} />
      </CardContent>
    </Card>
  );
}
