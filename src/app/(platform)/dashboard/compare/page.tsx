"use client";

import Link from "next/link";
import { Suspense, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQueries, useQuery } from "@tanstack/react-query";
import { Columns3, X } from "lucide-react";
import { toast } from "sonner";
import { businessApi, engagementApi, recommendationApi, toPage } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { useRememberList } from "@/lib/list-return";
import type { BusinessAnalytics, BusinessProfile, ChartSeries, FinancialRecord, SearchResult } from "@/lib/api/types";
import { PageHeader, RatingLabel, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { SegmentedControl } from "@/components/ui/tabs";
import { ChartPanel } from "@/components/charts/chart";
import { formatCurrency, formatPercentage, formatRatio, humanize, NOT_AVAILABLE } from "@/lib/utils";
import { BusinessTable } from "../discover/business-table";

const MAX = 5; // FR-10.4

function csvCell(v: string): string {
  return /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v;
}

/** Builds a CSV of the comparison table from the loaded business data (client-side export). */
function exportCsv(ids: number[], ds: (Detail | undefined)[]) {
  const header = ["Metric", ...ids.map((id, i) => ds[i]?.b.name ?? `#${id}`)];
  const lines = [header.map(csvCell).join(",")];
  for (const g of GROUPS) {
    for (const r of g.rows) {
      const cells = ds.map((d) => {
        if (!d) return NOT_AVAILABLE;
        const v = r.get(d);
        if (typeof v === "string" || typeof v === "number") return String(v);
        return r.text?.(d) || NOT_AVAILABLE;
      });
      lines.push([`${g.title}: ${r.label}`, ...cells].map(csvCell).join(","));
    }
  }
  const blob = new Blob([lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `business-comparison-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

interface Detail {
  b: BusinessProfile;
  a: BusinessAnalytics | null;
  f: FinancialRecord | null;
  all: FinancialRecord[];
  /** Recommendation match score (0..1) for the signed-in investor, when the business is in their list. */
  match?: number | null;
}

interface Row {
  label: string;
  /** Raw numeric value used for "Best" and differences-only; omit for non-numeric rows. */
  num?: (d: Detail) => number | null | undefined;
  /** Display value. */
  get: (d: Detail) => React.ReactNode;
  /** Comparable text value for differences-only on non-numeric rows. */
  text?: (d: Detail) => string;
  best?: "high";
}

const GROUPS: { title: string; rows: Row[] }[] = [
  {
    title: "Overview",
    rows: [
      { label: "Sector", get: (d) => d.b.sector || NOT_AVAILABLE, text: (d) => d.b.sector ?? "" },
      { label: "Type", get: (d) => humanize(d.b.business_type), text: (d) => d.b.business_type ?? "" },
      { label: "Verification", get: (d) => <VerificationBadge badge={d.b.badge} />, text: (d) => d.b.badge ?? "" },
      { label: "Average rating", num: (d) => d.b.average_rating || null, get: (d) => <RatingLabel value={d.b.average_rating} />, text: (d) => (d.b.average_rating ? `${d.b.average_rating.toFixed(1)} / 5` : ""), best: "high" },
      { label: "Tier", get: (d) => <TierBadge tier={d.b.tier} />, text: (d) => d.b.tier ?? "" },
      { label: "Funding sought", num: (d) => d.b.funding_sought, get: (d) => formatCurrency(d.b.funding_sought) },
    ],
  },
  {
    title: "Financials, latest fiscal year (PKR)",
    rows: [
      { label: "Fiscal year", num: (d) => d.f?.year, get: (d) => (d.f ? `FY${d.f.year}` : NOT_AVAILABLE) },
      { label: "Revenue", num: (d) => d.f?.revenue, get: (d) => formatCurrency(d.f?.revenue), best: "high" },
      { label: "Profit margin", num: (d) => d.f?.profit_margin, get: (d) => formatPercentage(d.f?.profit_margin), best: "high" },
      { label: "Revenue growth", num: (d) => d.f?.growth_rate, get: (d) => formatPercentage(d.f?.growth_rate), best: "high" },
    ],
  },
  {
    title: "Trust and analytics",
    rows: [
      { label: "Match score", num: (d) => d.match, get: (d) => formatRatio(d.match), best: "high" },
      { label: "Trust score", num: (d) => d.b.trust_score, get: (d) => (d.b.trust_score == null ? NOT_AVAILABLE : `${d.b.trust_score} / 100`), best: "high" },
      { label: "Success probability", num: (d) => d.a?.success_prob, get: (d) => formatRatio(d.a?.success_prob), best: "high" },
      { label: "Risk", get: (d) => (d.a?.risk ? humanize(d.a.risk) : NOT_AVAILABLE), text: (d) => d.a?.risk ?? "" },
      { label: "Health score", num: (d) => d.a?.health_score, get: (d) => d.a?.health_score ?? NOT_AVAILABLE, best: "high" },
    ],
  },
];

function bestIndex(row: Row, ds: (Detail | undefined)[]): number | null {
  if (row.best !== "high" || !row.num) return null;
  const vals = ds.map((d) => (d ? row.num!(d) : null));
  const known = vals.filter((v): v is number => typeof v === "number");
  if (known.length < 2) return null;
  const max = Math.max(...known);
  if (known.filter((v) => v === max).length > 1) return null;
  return vals.indexOf(max);
}

function differs(row: Row, ds: (Detail | undefined)[]): boolean {
  const vals = ds.map((d) => (d ? (row.num ? String(row.num(d) ?? "") : row.text?.(d) ?? "") : ""));
  return new Set(vals).size > 1;
}

function useIdsFromUrl() {
  const sp = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const initial = useMemo(
    () =>
      (sp.get("ids") ?? "")
        .split(",")
        .map(Number)
        .filter((n) => Number.isInteger(n) && n > 0)
        .slice(0, MAX),
    // Only read once on mount; afterwards state is the source of truth.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );
  const [ids, setIds] = useState<number[]>(initial);
  useEffect(() => {
    const next = new URLSearchParams(window.location.search);
    if (ids.length) next.set("ids", ids.join(","));
    else next.delete("ids");
    const qs = next.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [ids, pathname, router]);
  return [ids, setIds] as const;
}

function CompareView() {
  const [ids, setIds] = useIdsFromUrl();
  const [diffOnly, setDiffOnly] = useState(false);
  const [mobilePair, setMobilePair] = useState<string>("0-1");
  const { user } = useAuth();
  useRememberList(user?.user_id);
  const [pdfBusy, setPdfBusy] = useState(false);
  const downloadPdf = async () => {
    setPdfBusy(true);
    try {
      const blob = await engagementApi.comparePdf(ids);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "venturebridge-comparison.pdf";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (e) {
      toast.error(errorMessage(e));
    } finally {
      setPdfBusy(false);
    }
  };

  const details = useQueries({
    queries: ids.map((id) => ({
      queryKey: ["compare", id],
      queryFn: async (): Promise<Detail> => {
        const [b, a, f] = await Promise.all([
          businessApi.get(id),
          businessApi.analytics(id).catch(() => null),
          businessApi.businessFinancials(id).catch(() => [] as FinancialRecord[]),
        ]);
        const all = [...f].sort((x, y) => x.year - y.year);
        return { b, a, f: all[all.length - 1] ?? null, all };
      },
    })),
  });

  const toggle = (r: SearchResult) =>
    setIds((cur) => {
      if (cur.includes(r.business_id)) return cur.filter((x) => x !== r.business_id);
      if (cur.length >= MAX) {
        toast.error(`You can compare up to ${MAX} businesses. Remove one first.`);
        return cur;
      }
      return [...cur, r.business_id];
    });
  const remove = (id: number) => setIds((cur) => cur.filter((x) => x !== id));

  const matches = useQuery({
    queryKey: ["recommendations", "compare"],
    queryFn: async () => toPage(await recommendationApi.list(1, 100, true), 1, 100),
    enabled: user?.role === "investor",
    retry: false,
  });
  const loaded: (Detail | undefined)[] = details.map((d, i) =>
    d.data ? { ...d.data, match: matches.data?.items.find((r) => r.business_id === ids[i])?.score ?? null } : d.data,
  );
  const pending = details.some((d) => d.isPending);
  const failed = details.filter((d) => d.isError);

  // Mobile (<640): show two businesses at once, chosen with a segmented control.
  const pairs = useMemo(() => {
    const out: { value: string; label: string }[] = [];
    for (let i = 0; i < ids.length; i++)
      for (let j = i + 1; j < ids.length; j++)
        out.push({ value: `${i}-${j}`, label: `${loaded[i]?.b.name ?? `#${ids[i]}`} / ${loaded[j]?.b.name ?? `#${ids[j]}`}` });
    return out;
  }, [ids, loaded]);
  const pairIdx = (pairs.find((p) => p.value === mobilePair) ?? pairs[0])?.value.split("-").map(Number) ?? [];
  const visibleOnMobile = (i: number) => ids.length <= 2 || pairIdx.includes(i);

  const revenueSeries: ChartSeries | null = useMemo(() => {
    const ok = loaded.filter((d): d is Detail => !!d);
    if (ok.length === 0) return null;
    const years = [...new Set(ok.flatMap((d) => d.all.map((r) => r.year)))].sort((a, b) => a - b);
    if (years.length === 0) return null;
    return {
      labels: years.map((y) => `FY${y}`),
      datasets: ok.map((d) => ({ label: d.b.name, data: years.map((y) => d.all.find((r) => r.year === y)?.revenue ?? null) })),
      unit: "PKR",
    };
  }, [loaded]);

  const colCls = (i: number) => (visibleOnMobile(i) ? "" : "hidden sm:table-cell");

  return (
    <>
      <PageHeader
        title={`Compare businesses${ids.length ? ` (${ids.length} of ${MAX})` : ""}`}
        description={`Select up to ${MAX} businesses to compare side by side. Match score is fit with your preferences; trust score (0 to 100) reflects document checks; Tier 1 is strongest; health score (0 to 100) reflects growth and stability.`}
        actions={
          ids.length > 0 ? (
            <>
              <Button variant="secondary" onClick={() => document.getElementById("business-table-title")?.scrollIntoView({ behavior: "smooth" })}>
                Add business
              </Button>
              <Button variant="secondary" disabled={pending || loaded.every((d) => !d)} onClick={() => exportCsv(ids, loaded)}>
                Download CSV
              </Button>
              {user?.role === "investor" && (
                <Button variant="secondary" disabled={ids.length < 2} loading={pdfBusy} onClick={downloadPdf}>
                  Download PDF report
                </Button>
              )}
              <Button variant="secondary" disabled={pending} onClick={() => window.print()}>
                Print / Save PDF
              </Button>
              <Button variant="ghost" onClick={() => setIds([])}>Clear selection</Button>
            </>
          ) : undefined
        }
      />
      <div className="space-y-6">
        {ids.length === 0 ? (
          <EmptyState
            icon={Columns3}
            title="No businesses selected"
            description="Tick Compare next to businesses in the list below. You can also add businesses from Recommendations."
          />
        ) : pending ? (
          <TableSkeleton rows={8} columns={ids.length + 1} label="Loading comparison" />
        ) : (
          <section aria-labelledby="compare-title" className="space-y-3">
            <h2 id="compare-title" className="sr-only">Comparison</h2>
            {failed.length > 0 && (
              <ErrorState
                title={`Could not load ${failed.length === 1 ? "one business" : `${failed.length} businesses`}`}
                error={failed[0].error}
                onRetry={() => failed.forEach((f) => f.refetch())}
              />
            )}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <label className="inline-flex min-h-10 items-center gap-2 text-sm text-ink-2">
                <input type="checkbox" className="size-4 accent-[var(--color-primary)]" checked={diffOnly} onChange={(e) => setDiffOnly(e.target.checked)} />
                Show differences only
              </label>
              {ids.length > 2 && (
                <div className="sm:hidden">
                  <SegmentedControl label="Businesses shown" size="xs" value={pairIdx.join("-")} onChange={setMobilePair} items={pairs} />
                </div>
              )}
            </div>
            <div className="max-h-[70vh] overflow-auto rounded-lg border border-border bg-surface">
              <table className="tabular w-full border-separate border-spacing-0 text-left text-sm">
                <caption className="sr-only">Business comparison. Best values are labelled Best.</caption>
                <thead>
                  <tr>
                    <th scope="col" className="sticky left-0 top-0 z-20 min-w-36 border-b border-border bg-subtle px-4 py-2.5 text-sm font-medium text-muted sm:min-w-48">
                      Metric
                    </th>
                    {ids.map((id, i) => {
                      const d = loaded[i];
                      return (
                        <th key={id} scope="col" className={`sticky top-0 z-10 min-w-40 border-b border-border bg-subtle px-4 py-2.5 align-top sm:min-w-[200px] ${colCls(i)}`}>
                          <div className="flex items-start justify-between gap-2">
                            {d ? (
                              <Link href={`/dashboard/businesses/${id}`} className="font-semibold text-ink hover:underline">{d.b.name}</Link>
                            ) : (
                              <span className="font-medium text-danger">Could not load #{id}</span>
                            )}
                            <button
                              type="button"
                              onClick={() => remove(id)}
                              aria-label={`Remove ${d?.b.name ?? `business ${id}`} from comparison`}
                              className="-mr-1 inline-flex size-8 shrink-0 items-center justify-center rounded-md text-muted hover:bg-hover hover:text-ink"
                            >
                              <X className="size-4" aria-hidden />
                            </button>
                          </div>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                {GROUPS.map((g) => {
                  const rows = diffOnly ? g.rows.filter((r) => differs(r, loaded)) : g.rows;
                  if (rows.length === 0) return null;
                  return (
                    <tbody key={g.title}>
                      <tr>
                        <th scope="colgroup" colSpan={ids.length + 1} className="border-b border-border bg-page px-4 py-2 text-xs font-medium uppercase tracking-wide text-muted">
                          <span className="sticky left-4">{g.title}</span>
                        </th>
                      </tr>
                      {rows.map((r) => {
                        const best = bestIndex(r, loaded);
                        return (
                          <tr key={r.label} className="hover:bg-hover">
                            <th scope="row" className="sticky left-0 z-[1] border-b border-border bg-surface px-4 py-2.5 font-normal text-ink-2">{r.label}</th>
                            {ids.map((id, i) => {
                              const d = loaded[i];
                              const isBest = best === i;
                              return (
                                <td key={id} className={`border-b border-border px-4 py-2.5 ${r.num ? "text-right" : ""} ${colCls(i)}`}>
                                  <span className={isBest ? "font-semibold text-ink" : "text-ink"}>{d ? r.get(d) : NOT_AVAILABLE}</span>
                                  {isBest && <span className="ml-2 text-xs font-medium text-success">Best</span>}
                                </td>
                              );
                            })}
                          </tr>
                        );
                      })}
                    </tbody>
                  );
                })}
              </table>
            </div>
            {diffOnly && GROUPS.every((g) => g.rows.every((r) => !differs(r, loaded))) && (
              <p className="text-sm text-muted">All compared values are identical.</p>
            )}
            <ChartPanel
              title="Revenue by fiscal year (PKR)"
              description="Reported revenue for each selected business."
              series={revenueSeries}
              type="bar"
              minPoints={1}
              insufficientMessage="Insufficient data: the selected businesses have not reported revenue yet."
              ariaLabel="Grouped bar chart of revenue by fiscal year for the selected businesses"
            />
          </section>
        )}
        <BusinessTable selectable selected={ids} onToggle={toggle} title="Find businesses to compare" />
      </div>
    </>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<TableSkeleton columns={4} label="Loading comparison" />}>
      <CompareView />
    </Suspense>
  );
}
