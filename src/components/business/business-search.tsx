"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { searchApi } from "@/lib/api/endpoints";
import type { SearchParams, SearchResult } from "@/lib/api/types";
import { SECTORS, TIERS } from "@/lib/validation";
import { Pagination, Table, Td, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatCompactCurrency, formatPercentage, NOT_AVAILABLE } from "@/lib/utils";

const SIZE = 20;

export function BusinessSearch({
  selectable,
  selected,
  onToggle,
}: {
  selectable?: boolean;
  selected?: number[];
  onToggle?: (b: SearchResult) => void;
}) {
  const [draft, setDraft] = useState<SearchParams>({ sort: "relevance" });
  const [params, setParams] = useState<SearchParams>({ sort: "relevance", page: 1, size: SIZE });
  const q = useQuery({
    queryKey: ["search", params],
    queryFn: () => searchApi.search(params),
    placeholderData: keepPreviousData,
  });
  const num = (s: string) => (s === "" ? undefined : Number(s));
  return (
    <div className="space-y-4">
      <form
        className="grid gap-3 rounded-lg border border-border bg-surface p-4 sm:grid-cols-2 lg:grid-cols-4"
        onSubmit={(e) => {
          e.preventDefault();
          setParams({ ...draft, page: 1, size: SIZE });
        }}
      >
        <Input label="Keyword" value={draft.q ?? ""} onChange={(e) => setDraft({ ...draft, q: e.target.value })} placeholder="Name or description" />
        <Select label="Sector" placeholder="All sectors" options={SECTORS.map((s) => ({ value: s, label: s }))} value={draft.sector ?? ""} onChange={(e) => setDraft({ ...draft, sector: e.target.value || undefined })} />
        <Select label="Tier" placeholder="Any tier" options={TIERS} value={draft.tier ?? ""} onChange={(e) => setDraft({ ...draft, tier: e.target.value || undefined })} />
        <Select
          label="Sort by"
          options={[
            { value: "relevance", label: "Relevance" },
            { value: "trust_score", label: "Trust Score" },
            { value: "revenue", label: "Revenue" },
            { value: "growth", label: "Growth" },
            { value: "name", label: "Name" },
            { value: "date", label: "Newest" },
          ]}
          value={draft.sort ?? "relevance"}
          onChange={(e) => setDraft({ ...draft, sort: e.target.value })}
        />
        <Input label="Min revenue (PKR)" type="number" value={draft.min_revenue ?? ""} onChange={(e) => setDraft({ ...draft, min_revenue: num(e.target.value) })} />
        <Input label="Max revenue (PKR)" type="number" value={draft.max_revenue ?? ""} onChange={(e) => setDraft({ ...draft, max_revenue: num(e.target.value) })} />
        <Input label="Min growth (%)" type="number" value={draft.min_growth ?? ""} onChange={(e) => setDraft({ ...draft, min_growth: num(e.target.value) })} />
        <div className="flex items-end gap-3">
          <label className="flex h-10 items-center gap-2 text-sm">
            <input type="checkbox" checked={draft.verified === "verified"} onChange={(e) => setDraft({ ...draft, verified: e.target.checked ? "verified" : undefined })} />
            Verified only
          </label>
        </div>
        <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
          <Button type="submit">Search</Button>
          <Button
            variant="secondary"
            onClick={() => {
              setDraft({ sort: "relevance" });
              setParams({ sort: "relevance", page: 1, size: SIZE });
            }}
          >
            Clear filters
          </Button>
        </div>
      </form>
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No businesses match these filters" description="Try removing some filters." />}>
        {(d) => (
          <>
            <Table head={[...(selectable ? ["Compare"] : []), "Business", "Sector", "Badge", "Tier", "Trust", "Revenue", "Growth"]} caption="Search results">
              {d.items.map((b) => (
                <tr key={b.business_id}>
                  {selectable && (
                    <Td>
                      <input
                        type="checkbox"
                        aria-label={`Compare ${b.name}`}
                        checked={selected?.includes(b.business_id) ?? false}
                        onChange={() => onToggle?.(b)}
                      />
                    </Td>
                  )}
                  <Td><Link href={`/dashboard/businesses/${b.business_id}`} className="font-medium hover:text-primary">{b.name}</Link></Td>
                  <Td>{b.sector}</Td>
                  <Td><VerificationBadge badge={b.badge} /></Td>
                  <Td><TierBadge tier={b.tier} /></Td>
                  <Td className="tabular">{b.trust_score ?? NOT_AVAILABLE}</Td>
                  <Td className="tabular">{formatCompactCurrency(b.revenue)}</Td>
                  <Td className="tabular">{formatPercentage(b.growth_rate)}</Td>
                </tr>
              ))}
            </Table>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={(p) => setParams({ ...params, page: p })} />
          </>
        )}
      </QueryState>
    </div>
  );
}
