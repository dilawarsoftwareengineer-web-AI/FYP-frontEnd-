"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { adminApi } from "@/lib/api/endpoints";
import { PageHeader, Pagination, Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

const SIZE = 50;

export default function AuditLogsPage() {
  const [draft, setDraft] = useState({ from: "", to: "", actor: "" });
  const [filters, setFilters] = useState(draft);
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["admin", "audit", filters, page],
    queryFn: () => adminApi.auditLogs({ from: filters.from || undefined, to: filters.to || undefined, actor: filters.actor || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <PageHeader title="Audit Logs" description="Append-only record of profile edits, overrides, moderation and administrative actions (FR-12.1, BR-12)." />
      <form
        className="mb-4 grid gap-3 rounded-lg border border-border bg-surface p-4 sm:grid-cols-4 sm:items-end"
        onSubmit={(e) => { e.preventDefault(); setFilters(draft); setPage(1); }}
      >
        <Input label="From" type="date" value={draft.from} onChange={(e) => setDraft({ ...draft, from: e.target.value })} />
        <Input label="To" type="date" value={draft.to} onChange={(e) => setDraft({ ...draft, to: e.target.value })} />
        <Input label="Actor ID" inputMode="numeric" value={draft.actor} onChange={(e) => setDraft({ ...draft, actor: e.target.value })} />
        <Button type="submit">Apply filters</Button>
      </form>
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No audit entries for these filters" />}>
        {(d) => (
          <>
            <Table head={["Time", "Actor", "Action", "Target", "Reason"]} caption="Audit log">
              {d.items.map((l) => (
                <tr key={String(l.id)}>
                  <Td className="tabular whitespace-nowrap">{formatDateTime(l.timestamp)}</Td>
                  <Td className="tabular">{l.actor_id ?? "System"}</Td>
                  <Td>{humanize(l.action)}</Td>
                  <Td>{l.target ?? [l.entity, l.entity_id].filter(Boolean).join(" #")}</Td>
                  <Td className="text-muted">{l.reason ?? "—"}</Td>
                </tr>
              ))}
            </Table>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
    </>
  );
}
