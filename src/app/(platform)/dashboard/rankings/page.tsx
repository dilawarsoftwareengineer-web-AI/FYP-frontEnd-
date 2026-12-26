"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Trophy } from "lucide-react";
import { rankingApi } from "@/lib/api/endpoints";
import type { RankingRow } from "@/lib/api/types";
import { SECTORS, TIERS } from "@/lib/validation";
import { CompactSelect, DataTable, PageHeader, Pagination, RatingLabel, TierBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";

export default function RankingsPage() {
  const [sector, setSector] = useState("");
  const [tier, setTier] = useState("");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);
  const q = useQuery({
    queryKey: ["rankings", sector, tier, page, size],
    queryFn: () => rankingApi.list({ sector: sector || undefined, tier: tier || undefined, page, size }),
    placeholderData: keepPreviousData,
  });
  const columns: DataColumn<RankingRow>[] = [
    { key: "position", header: "Rank", numeric: true, cell: (r) => <span className="font-semibold text-ink">#{r.position}</span> },
    {
      key: "name",
      header: "Business",
      mobile: "title",
      cell: (r) => <Link href={`/dashboard/businesses/${r.business_id}`} className="font-medium text-ink hover:underline">{r.name}</Link>,
    },
    { key: "sector", header: "Sector", cell: (r) => `${r.sector} (#${r.sector_position})` },
    { key: "tier", header: "Tier", mobile: "status", cell: (r) => <TierBadge tier={r.tier} /> },
    { key: "score", header: "Score", numeric: true, cell: (r) => (r.score * 100).toFixed(1) },
    { key: "trust", header: "Trust", numeric: true, cell: (r) => r.trust_score ?? "—" },
    { key: "rating", header: "Rating", numeric: true, cell: (r) => <RatingLabel value={r.average_rating} /> },
  ];
  return (
    <>
      <PageHeader
        title="Rankings"
        description="Verified businesses ordered by tier, then ranking score, then Trust Score. The score weighs revenue (35%), revenue growth (30%), age (15%), Trust Score (10%) and investor rating (10%)."
        meta={q.data ? `${q.data.total_ranked} ranked businesses` : undefined}
        actions={
          <div className="flex flex-wrap gap-2">
            <CompactSelect label="Sector" hideLabel value={sector} onChange={(v) => { setSector(v); setPage(1); }}
              options={[{ value: "", label: "All sectors" }, ...SECTORS.map((s) => ({ value: s, label: s }))]} />
            <CompactSelect label="Tier" hideLabel value={tier} onChange={(v) => { setTier(v); setPage(1); }}
              options={[{ value: "", label: "Any tier" }, ...TIERS]} />
          </div>
        }
      />
      <DataTable
        caption="Ranked businesses"
        columns={columns}
        rows={q.data?.items}
        rowKey={(r) => r.business_id}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        minWidth={720}
        empty={<EmptyState bordered={false} icon={Trophy} title="No ranked businesses" description="Businesses appear here once verified and with financial records." />}
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={page} size={size} total={q.data.total} onPage={setPage} onSizeChange={(s) => { setSize(s); setPage(1); }} /> : undefined}
      />
    </>
  );
}
