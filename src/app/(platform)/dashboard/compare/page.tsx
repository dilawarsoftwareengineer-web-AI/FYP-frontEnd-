"use client";

import { useState } from "react";
import { useQueries } from "@tanstack/react-query";
import { toast } from "sonner";
import { businessApi } from "@/lib/api/endpoints";
import type { BusinessAnalytics, BusinessProfile, FinancialRecord, SearchResult } from "@/lib/api/types";
import { PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, LoadingBlock } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { BusinessSearch } from "@/components/business/business-search";
import { formatCurrency, formatPercentage, formatRatio, humanize, NOT_AVAILABLE } from "@/lib/utils";

const MAX = 3;

interface Row {
  label: string;
  get: (b: BusinessProfile, a: BusinessAnalytics | null, f: FinancialRecord | null) => React.ReactNode;
}

const ROWS: Row[] = [
  { label: "Sector", get: (b) => b.sector },
  { label: "Type", get: (b) => humanize(b.business_type) },
  { label: "Badge", get: (b) => <VerificationBadge badge={b.badge} /> },
  { label: "Tier", get: (b) => <TierBadge tier={b.tier} /> },
  { label: "Trust Score", get: (b) => b.trust_score ?? NOT_AVAILABLE },
  { label: "Funding sought", get: (b) => formatCurrency(b.funding_sought) },
  { label: "Latest revenue", get: (_b, _a, f) => formatCurrency(f?.revenue) },
  { label: "Profit margin", get: (_b, _a, f) => formatPercentage(f?.profit_margin) },
  { label: "Growth rate", get: (_b, _a, f) => formatPercentage(f?.growth_rate) },
  { label: "Success probability", get: (_b, a) => formatRatio(a?.success_prob) },
  { label: "Risk", get: (_b, a) => (a?.risk ? humanize(a.risk) : NOT_AVAILABLE) },
  { label: "Health score", get: (_b, a) => a?.health_score ?? NOT_AVAILABLE },
];

export default function ComparePage() {
  const [ids, setIds] = useState<number[]>([]);
  const details = useQueries({
    queries: ids.map((id) => ({
      queryKey: ["compare", id],
      queryFn: async () => {
        const [b, a, f] = await Promise.all([
          businessApi.get(id),
          businessApi.analytics(id).catch(() => null),
          businessApi.businessFinancials(id).catch(() => [] as FinancialRecord[]),
        ]);
        const latest = [...f].sort((x, y) => y.year - x.year)[0] ?? null;
        return { b, a, f: latest };
      },
    })),
  });
  const toggle = (r: SearchResult) =>
    setIds((cur) => {
      if (cur.includes(r.business_id)) return cur.filter((x) => x !== r.business_id);
      if (cur.length >= MAX) {
        toast.error(`You can compare up to ${MAX} businesses.`);
        return cur;
      }
      return [...cur, r.business_id];
    });

  return (
    <>
      <PageHeader
        title="Compare Businesses"
        description={`Select up to ${MAX} businesses below to compare reported figures and analytics side by side.`}
        actions={ids.length > 0 ? <Button variant="secondary" onClick={() => setIds([])}>Clear selection</Button> : undefined}
      />
      <div className="space-y-6">
        {ids.length === 0 ? (
          <EmptyState title="No businesses selected" description="Tick the Compare box next to businesses in the list below." />
        ) : details.some((d) => d.isPending) ? (
          <LoadingBlock rows={4} />
        ) : (
          <div className="overflow-x-auto rounded-lg border border-border bg-surface">
            <table className="tabular w-full min-w-[560px] text-left text-sm">
              <caption className="sr-only">Business comparison</caption>
              <thead className="border-b border-border bg-page">
                <tr>
                  <th scope="col" className="px-4 py-2.5 text-xs font-medium uppercase text-muted">Metric</th>
                  {details.map((d, i) =>
                    d.data ? (
                      <th key={ids[i]} scope="col" className="px-4 py-2.5 font-semibold">{d.data.b.name}</th>
                    ) : (
                      <th key={ids[i]} scope="col" className="px-4 py-2.5 text-danger">Failed to load</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {ROWS.map((r) => (
                  <tr key={r.label}>
                    <th scope="row" className="px-4 py-2.5 font-medium text-muted">{r.label}</th>
                    {details.map((d, i) => (
                      <td key={ids[i]} className="px-4 py-2.5">{d.data ? r.get(d.data.b, d.data.a, d.data.f) : NOT_AVAILABLE}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <BusinessSearch selectable selected={ids} onToggle={toggle} />
      </div>
    </>
  );
}
