"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { replaceQuery } from "@/lib/url-query";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { LayoutGrid, Rows3, SearchX, SlidersHorizontal } from "lucide-react";
import { searchApi } from "@/lib/api/endpoints";
import type { SearchParams, SearchResult } from "@/lib/api/types";
import { TIERS } from "@/lib/validation";
import { useRememberList } from "@/lib/list-return";
import { useAuth } from "@/providers/auth-provider";
import { useSectorOptions } from "@/hooks/use-sector-options";
import { Monogram } from "@/components/shared/monogram";
import {
  CompactSelect,
  DataTable,
  FiltersBar,
  Pagination,
  RatingLabel,
  TierBadge,
  VerificationBadge,
  type AppliedFilter,
  type DataColumn,
} from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/states";
import { Button, buttonClasses } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { SegmentedControl } from "@/components/ui/tabs";
import { cn, formatCompactCurrency, formatPercentage, NOT_AVAILABLE } from "@/lib/utils";

const SORTS = [
  { value: "relevance", label: "Relevance" },
  { value: "rank", label: "Ranking" },
  { value: "trust_score", label: "Trust Score" },
  { value: "revenue", label: "Revenue" },
  { value: "growth", label: "Growth" },
  { value: "name", label: "Name" },
  { value: "date", label: "Newest" },
];
const VERIFIED = [
  { value: "", label: "Any status" },
  { value: "verified", label: "Verified" },
  { value: "pending", label: "Pending" },
  { value: "not_verified", label: "Not verified" },
];
const SIZES = [10, 20, 50];

/** Reads filter state from the URL so searches are shareable and survive reloads (spec 3.11). */
function useUrlParams() {
  const sp = useSearchParams();
  const num = (k: string) => {
    const v = sp.get(k);
    return v === null || v === "" || Number.isNaN(Number(v)) ? undefined : Number(v);
  };
  const params: SearchParams = {
    q: sp.get("q") ?? undefined,
    sector: sp.get("sector") ?? undefined,
    tier: sp.get("tier") ?? undefined,
    verified: (sp.get("verified") as SearchParams["verified"]) ?? undefined,
    min_revenue: num("min_revenue"),
    max_revenue: num("max_revenue"),
    min_growth: num("min_growth"),
    sort: sp.get("sort") ?? "relevance",
    order: sp.get("order") === "asc" ? "asc" : undefined,
    page: num("page") ?? 1,
    size: SIZES.includes(num("size") ?? 0) ? num("size") : 20,
  };
  const update = (patch: Partial<SearchParams>, resetPage = true) => {
    const merged: Record<string, unknown> = { ...patch, ...(resetPage && !("page" in patch) ? { page: 1 } : {}) };
    replaceQuery((next) => {
      for (const [k, v] of Object.entries(merged)) {
        if (v === undefined || v === null || v === "" || (k === "page" && v === 1) || (k === "sort" && v === "relevance")) next.delete(k);
        else next.set(k, String(v));
      }
    });
  };
  return { params, update };
}

function MoreFiltersDialog({ params, onApply, onClose }: { params: SearchParams; onApply: (p: Partial<SearchParams>) => void; onClose: () => void }) {
  const [minRev, setMinRev] = useState(params.min_revenue?.toString() ?? "");
  const [maxRev, setMaxRev] = useState(params.max_revenue?.toString() ?? "");
  const [minGrowth, setMinGrowth] = useState(params.min_growth?.toString() ?? "");
  const [err, setErr] = useState<string | null>(null);
  const num = (s: string) => (s === "" ? undefined : Number(s));
  return (
    <Dialog
      open
      onClose={onClose}
      size="form"
      title="More filters"
      description="Narrow results by reported revenue and growth."
      footer={
        <>
          <Button
            variant="secondary"
            onClick={() => {
              onApply({ min_revenue: undefined, max_revenue: undefined, min_growth: undefined });
              onClose();
            }}
          >
            Reset
          </Button>
          <Button
            onClick={() => {
              const a = num(minRev);
              const b = num(maxRev);
              if (a !== undefined && b !== undefined && a > b) return setErr("Minimum revenue cannot exceed maximum revenue.");
              onApply({ min_revenue: a, max_revenue: b, min_growth: num(minGrowth) });
              onClose();
            }}
          >
            Apply filters
          </Button>
        </>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Input label="Minimum revenue" prefix="PKR" numeric type="number" inputMode="numeric" value={minRev} onChange={(e) => setMinRev(e.target.value)} />
        <Input label="Maximum revenue" prefix="PKR" numeric type="number" inputMode="numeric" value={maxRev} onChange={(e) => setMaxRev(e.target.value)} error={err ?? undefined} />
        <Input label="Minimum growth" suffix="%" numeric type="number" step="any" value={minGrowth} onChange={(e) => setMinGrowth(e.target.value)} />
      </div>
    </Dialog>
  );
}

function BusinessCard({ b, selectable, checked, onToggle }: { b: SearchResult; selectable?: boolean; checked?: boolean; onToggle?: () => void }) {
  return (
    <li className={cn("flex flex-col rounded-lg border border-border bg-surface p-4", checked && "border-primary bg-primary-subtle")}>
      <div className="flex items-start justify-between gap-3">
        <Monogram name={b.name} />
        <div className="min-w-0 flex-1">
          <Link href={`/dashboard/businesses/${b.business_id}`} className="font-medium text-ink hover:underline">
            {b.name}
          </Link>
          <p className="text-sm text-muted">{b.sector}</p>
        </div>
        <VerificationBadge badge={b.badge} />
      </div>
      <dl className="tabular mt-4 grid grid-cols-2 gap-3 text-sm">
        <div><dt className="text-xs text-muted">Funding sought</dt><dd className="text-ink">{formatCompactCurrency(b.funding_sought)}</dd></div>
        <div><dt className="text-xs text-muted">Revenue</dt><dd className="text-ink">{formatCompactCurrency(b.revenue)}</dd></div>
        <div><dt className="text-xs text-muted">Growth</dt><dd className="text-ink">{formatPercentage(b.growth_rate)}</dd></div>
        <div><dt className="text-xs text-muted">Trust</dt><dd className="text-ink">{b.trust_score ?? NOT_AVAILABLE}</dd></div>
        <div><dt className="text-xs text-muted">Rating</dt><dd className="text-ink"><RatingLabel value={b.average_rating} /></dd></div>
        <div><dt className="text-xs text-muted">Rank</dt><dd className="text-ink">{b.rank_position ? `#${b.rank_position}` : "Unranked"}</dd></div>
      </dl>
      <div className="mt-4 flex items-center justify-between gap-2 border-t border-border pt-3">
        {selectable ? (
          <label className="inline-flex min-h-10 items-center gap-2 text-sm text-ink-2">
            <input type="checkbox" className="size-4 accent-[var(--color-primary)]" checked={!!checked} onChange={onToggle} />
            Compare
          </label>
        ) : (
          <TierBadge tier={b.tier} />
        )}
        {selectable && <TierBadge tier={b.tier} />}
        <Link href={`/dashboard/businesses/${b.business_id}`} className={buttonClasses("ghost", "sm")} aria-label={`View ${b.name}`}>
          View
        </Link>
      </div>
    </li>
  );
}

export function BusinessTable({
  selectable,
  selected,
  onToggle,
  title,
}: {
  selectable?: boolean;
  selected?: number[];
  onToggle?: (b: SearchResult) => void;
  /** Optional heading rendered above the filters (used on Compare). */
  title?: string;
}) {
  const { params, update } = useUrlParams();
  useRememberList(useAuth().user?.user_id);
  const [search, setSearch] = useState(params.q ?? "");
  const [view, setView] = useState<"table" | "cards">("table");
  const [more, setMore] = useState(false);
  const sectors = useSectorOptions();

  // Keep the box in sync when the top-bar search changes ?q= while on this page.
  const urlQ = params.q ?? "";
  const [prevUrlQ, setPrevUrlQ] = useState(urlQ);
  if (prevUrlQ !== urlQ) {
    setPrevUrlQ(urlQ);
    setSearch(urlQ);
  }
  // Debounced search to URL.
  useEffect(() => {
    if (search === urlQ) return;
    const t = setTimeout(() => update({ q: search.trim() || undefined }), 350);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const q = useQuery({
    queryKey: ["search", params],
    queryFn: () => searchApi.search(params),
    placeholderData: keepPreviousData,
  });

  const paramsKey = JSON.stringify(params);
  const applied: AppliedFilter[] = useMemo(() => {
    const a: AppliedFilter[] = [];
    if (params.q) a.push({ key: "q", label: "Keyword", value: params.q, onRemove: () => update({ q: undefined }) });
    if (params.sector) a.push({ key: "sector", label: "Sector", value: params.sector, onRemove: () => update({ sector: undefined }) });
    if (params.tier) a.push({ key: "tier", label: "Tier", value: TIERS.find((t) => t.value === params.tier)?.label ?? params.tier, onRemove: () => update({ tier: undefined }) });
    if (params.verified) a.push({ key: "verified", label: "Status", value: VERIFIED.find((v) => v.value === params.verified)?.label ?? params.verified, onRemove: () => update({ verified: undefined }) });
    if (params.min_revenue !== undefined) a.push({ key: "min_revenue", label: "Min revenue", value: formatCompactCurrency(params.min_revenue), onRemove: () => update({ min_revenue: undefined }) });
    if (params.max_revenue !== undefined) a.push({ key: "max_revenue", label: "Max revenue", value: formatCompactCurrency(params.max_revenue), onRemove: () => update({ max_revenue: undefined }) });
    if (params.min_growth !== undefined) a.push({ key: "min_growth", label: "Min growth", value: `${params.min_growth}%`, onRemove: () => update({ min_growth: undefined }) });
    return a;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paramsKey]);
  const moreCount = [params.min_revenue, params.max_revenue, params.min_growth].filter((x) => x !== undefined).length;
  const clearAll = () =>
    update({ q: undefined, sector: undefined, tier: undefined, verified: undefined, min_revenue: undefined, max_revenue: undefined, min_growth: undefined });

  const columns: DataColumn<SearchResult>[] = [
    {
      key: "name",
      header: "Business",
      mobile: "title",
      cell: (b) => (
        <div className="min-w-0">
          <Link href={`/dashboard/businesses/${b.business_id}`} className="font-medium text-ink hover:underline">{b.name}</Link>
        </div>
      ),
    },
    { key: "sector", header: "Sector", cell: (b) => b.sector || NOT_AVAILABLE },
    { key: "tier", header: "Tier", mobile: "hidden", cell: (b) => <TierBadge tier={b.tier} /> },
    {
      key: "rank",
      header: "Rank",
      numeric: true,
      cell: (b) => (b.rank_position ? `#${b.rank_position}` : <span className="text-muted">Unranked</span>),
    },
    { key: "revenue", header: "Revenue (PKR)", numeric: true, cell: (b) => formatCompactCurrency(b.revenue), mobileLabel: "Revenue" },
    { key: "growth", header: "Growth", numeric: true, cell: (b) => formatPercentage(b.growth_rate) },
    { key: "trust", header: "Trust", numeric: true, mobile: "hidden", cell: (b) => (b.trust_score ?? NOT_AVAILABLE) },
    { key: "rating", header: "Rating", numeric: true, cell: (b) => <RatingLabel value={b.average_rating} /> },
    { key: "status", header: "Status", mobile: "status", cell: (b) => <VerificationBadge badge={b.badge} dot /> },
  ];
  // Compare keeps the filters visible while picking, so selection is a plain column rather than the batch bar.
  if (selectable) {
    columns.unshift({
      key: "compare",
      header: <span className="sr-only">Compare</span>,
      mobileLabel: "Compare",
      mobile: "field",
      className: "w-10",
      cell: (b) => (
        <input
          type="checkbox"
          className="size-4 accent-[var(--color-primary)]"
          aria-label={`Compare ${b.name}`}
          checked={selected?.includes(b.business_id) ?? false}
          onChange={() => onToggle?.(b)}
        />
      ),
    });
  }

  const data = q.data;
  const filtered = applied.length > 0;
  const empty = (
    <EmptyState
      bordered={false}
      icon={SearchX}
      title={filtered ? "No businesses match these filters" : "No businesses yet"}
      description={filtered ? "Remove a filter or try a different keyword." : "Verified businesses appear here once they publish a profile."}
      action={filtered ? <Button variant="secondary" size="sm" onClick={clearAll}>Clear filters</Button> : undefined}
    />
  );

  const toolbar = (
    <FiltersBar
      search={search}
      onSearchChange={setSearch}
      searchPlaceholder="Search businesses"
      filters={
        <>
          <CompactSelect label="Sector" hideLabel value={params.sector ?? ""} onChange={(v) => update({ sector: v || undefined })} options={[{ value: "", label: "All sectors" }, ...sectors]} />
          <CompactSelect label="Tier" hideLabel value={params.tier ?? ""} onChange={(v) => update({ tier: v || undefined })} options={[{ value: "", label: "Any tier" }, ...TIERS]} />
          <CompactSelect label="Verification status" hideLabel value={params.verified ?? ""} onChange={(v) => update({ verified: (v || undefined) as SearchParams["verified"] })} options={VERIFIED} />
          <Button variant="secondary" size="sm" icon={<SlidersHorizontal className="size-4" aria-hidden />} onClick={() => setMore(true)}>
            More filters{moreCount > 0 ? ` (${moreCount})` : ""}
          </Button>
        </>
      }
      end={
        <>
          <CompactSelect label="Sort" value={params.sort ?? "relevance"} onChange={(v) => update({ sort: v })} options={SORTS} />
          {(params.sort ?? "relevance") !== "relevance" && (
            <CompactSelect label="Order" value={params.order ?? "desc"} onChange={(v) => update({ order: v === "asc" ? "asc" : undefined })}
              options={[{ value: "desc", label: "Descending" }, { value: "asc", label: "Ascending" }]} />
          )}
          <SegmentedControl
            label="View"
            size="sm"
            value={view}
            onChange={setView}
            items={[
              { value: "table", label: <span className="sr-only sm:not-sr-only">Table</span>, icon: <Rows3 className="size-4" aria-hidden /> },
              { value: "cards", label: <span className="sr-only sm:not-sr-only">Cards</span>, icon: <LayoutGrid className="size-4" aria-hidden /> },
            ]}
          />
        </>
      }
      applied={applied}
      onClearAll={clearAll}
      resultCount={data?.total ?? null}
      resultNoun={data?.total === 1 ? "business" : "businesses"}
    />
  );

  const pagination = data && data.total > 0 && (
    <Pagination
      inPanel={view === "table"}
      page={data.page}
      size={data.size}
      total={data.total}
      onPage={(p) => update({ page: p }, false)}
      onSizeChange={(s) => update({ size: s })}
      sizes={SIZES}
    />
  );

  return (
    <section aria-labelledby={title ? "business-table-title" : undefined} className="space-y-4">
      {title && <h2 id="business-table-title" className="text-md font-semibold text-ink">{title}</h2>}
      {view === "table" ? (
        <DataTable
          columns={columns}
          rows={data?.items}
          rowKey={(b) => b.business_id}
          caption="Businesses"
          loading={q.isPending}
          error={q.isError ? q.error : undefined}
          onRetry={() => q.refetch()}
          empty={empty}
          toolbar={toolbar}
          footer={pagination || undefined}
            isRowActive={(b) => !!selected?.includes(b.business_id)}
          minWidth={760}
        />
      ) : (
        <div className="space-y-4">
          <div className="rounded-lg border border-border bg-surface p-4">{toolbar}</div>
          {q.isPending ? (
            <LoadingBlock rows={4} label="Loading businesses" />
          ) : q.isError ? (
            <ErrorState error={q.error} onRetry={() => q.refetch()} title="Could not load businesses" />
          ) : !data || data.items.length === 0 ? (
            <div className="rounded-lg border border-border bg-surface">{empty}</div>
          ) : (
            <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {data.items.map((b) => (
                <BusinessCard key={b.business_id} b={b} selectable={selectable} checked={selected?.includes(b.business_id)} onToggle={() => onToggle?.(b)} />
              ))}
            </ul>
          )}
          {pagination}
        </div>
      )}
      {more && <MoreFiltersDialog params={params} onApply={(p) => update(p)} onClose={() => setMore(false)} />}
    </section>
  );
}
