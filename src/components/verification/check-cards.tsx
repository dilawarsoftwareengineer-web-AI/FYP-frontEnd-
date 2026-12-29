"use client";

import { useQuery } from "@tanstack/react-query";
import { Building2, FileSearch, Landmark, type LucideIcon } from "lucide-react";
import { trustApi, type TrustCase } from "@/lib/api/trust";
import type { VerificationStatus } from "@/lib/api/types";
import { StatusBadge } from "@/components/shared/misc";
import { formatDateTime, humanize } from "@/lib/utils";

type Check = TrustCase["checks"][number];

const stateBadge = (state: string) => (
  <StatusBadge status={state === "confirmed" ? "verified" : state === "mismatch" ? "rejected" : "draft"} label={humanize(state)} />
);

function CheckCard({ icon: Icon, title, note, children }: { icon: LucideIcon; title: string; note: string; children: React.ReactNode }) {
  return (
    <section aria-label={title} className="rounded-lg border border-border bg-surface p-4">
      <h2 className="flex items-center gap-2 text-sm font-semibold text-ink">
        <Icon className="size-4 text-primary" aria-hidden />
        {title}
      </h2>
      <div className="mt-2 space-y-2 text-sm text-ink">{children}</div>
      <p className="mt-2 text-xs text-muted">{note}</p>
    </section>
  );
}

function Results({ checks }: { checks: Check[] }) {
  if (!checks.length) return <p className="text-muted">Add your profile to see this check.</p>;
  return (
    <ul className="space-y-2">
      {checks.map((c) => (
        <li key={c.kind} className="flex flex-wrap items-center justify-between gap-2">
          <span>
            {c.name}
            {c.observed_at && <span className="block text-xs text-muted">{formatDateTime(c.observed_at)}</span>}
          </span>
          {stateBadge(c.state)}
        </li>
      ))}
    </ul>
  );
}

/** SECP, FBR and document integrity side by side. Each states what it rests on; none is a live government check. */
export function CheckCards({ status }: { status: VerificationStatus }) {
  const q = useQuery({ queryKey: ["trust", "mine"], queryFn: () => trustApi.mine(), retry: false });
  const checks = q.data?.checks ?? [];
  const uploaded = status.documents.length;
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <CheckCard icon={Building2} title="SECP registration" note="Recorded by an administrator from the official portal. It does not change the live score.">
        <Results checks={checks.filter((c) => c.kind === "secp_incorporation")} />
      </CheckCard>
      <CheckCard icon={Landmark} title="FBR and tax" note="Recorded by an administrator from official sources. It does not change the live score.">
        <Results checks={checks.filter((c) => c.kind !== "secp_incorporation")} />
      </CheckCard>
      <CheckCard icon={FileSearch} title="Document integrity" note="Automatic checks of your files. A flag asks for review and is not a finding of fraud.">
        {!uploaded ? (
          <p className="text-muted">No files to check yet.</p>
        ) : status.under_review ? (
          <StatusBadge status="under_review" label="Flagged for review" />
        ) : (
          <p>No open flag on your uploaded files.</p>
        )}
      </CheckCard>
    </div>
  );
}
