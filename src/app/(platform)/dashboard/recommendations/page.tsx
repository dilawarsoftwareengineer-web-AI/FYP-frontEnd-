"use client";

import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { replaceQuery } from "@/lib/url-query";
import { useAuth } from "@/providers/auth-provider";
import { useRememberList } from "@/lib/list-return";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkCheck, Compass, EyeOff, RefreshCw, SlidersHorizontal, Undo2 } from "lucide-react";
import { toast } from "sonner";
import { engagementApi, investorApi, messagingApi, recommendationApi, toPage } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { Recommendation } from "@/lib/api/types";
import { KpiGrid, KpiTile, PageHeader, Pagination, RatingLabel, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, QueryState, Skeleton } from "@/components/shared/states";
import { Tabs } from "@/components/ui/tabs";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Button, buttonClasses } from "@/components/ui/button";
import { formatCurrency, formatPercentage, formatRelativeTime, humanize, NOT_AVAILABLE } from "@/lib/utils";
import { MatchBar, MatchFactors, MatchReasons, reasonsOf } from "./match";
import { Monogram } from "@/components/shared/monogram";

const SIZE = 10;
const MAX_COMPARE = 5; // FR-10.4

function RecSkeleton() {
  return (
    <div role="status" aria-label="Loading recommendations" className="divide-y divide-border rounded-lg border border-border bg-surface">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="space-y-2 px-5 py-4">
          <Skeleton className="h-4 w-56" />
          <Skeleton className="h-3 w-40" />
          <Skeleton className="h-3 w-3/4" />
        </div>
      ))}
    </div>
  );
}

type Feedback = "saved" | "dismissed" | null;

function RecRow({ r, checked, onCheck, onFeedback, busy }: { r: Recommendation; checked: boolean; onCheck: () => void; onFeedback: (f: Feedback) => void; busy: boolean }) {
  const name = r.name ?? `Business #${r.business_id}`;
  const href = `/dashboard/businesses/${r.business_id}`;
  return (
    <li className={checked ? "bg-primary-subtle" : undefined}>
      <div className="flex gap-3 px-4 py-4 sm:px-5">
        <input
          type="checkbox"
          className="mt-1 size-4 shrink-0 accent-[var(--color-primary)]"
          aria-label={`Select ${name} for comparison`}
          checked={checked}
          onChange={onCheck}
        />
        <div className="min-w-0 flex-1">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
            <div className="flex min-w-0 gap-3">
              <Monogram name={name} />
              <div className="min-w-0">
                <Link href={href} className="font-display text-md font-semibold text-ink hover:underline">{name}</Link>
                <p className="mt-0.5 flex flex-wrap items-center gap-2 text-sm text-muted">
                  <span>{r.sector || NOT_AVAILABLE}</span>
                  {r.badge && <VerificationBadge badge={r.badge} />}
                  <TierBadge tier={r.tier} />
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-3 sm:shrink-0 sm:flex-nowrap">
              <MatchBar score={r.score} />
              {r.feedback === "dismissed" ? (
                <Button size="sm" variant="ghost" disabled={busy} icon={<Undo2 className="size-4" aria-hidden />} onClick={() => onFeedback(null)} aria-label={`Restore ${name}`}>Restore</Button>
              ) : (
                <>
                  <Button size="sm" variant="ghost" disabled={busy} aria-pressed={r.feedback === "saved"}
                    icon={r.feedback === "saved" ? <BookmarkCheck className="size-4" aria-hidden /> : <Bookmark className="size-4" aria-hidden />}
                    onClick={() => onFeedback(r.feedback === "saved" ? null : "saved")} aria-label={`${r.feedback === "saved" ? "Unsave" : "Save"} ${name}`}>
                    {r.feedback === "saved" ? "Saved" : "Save"}
                  </Button>
                  <Button size="sm" variant="ghost" disabled={busy} icon={<EyeOff className="size-4" aria-hidden />} onClick={() => onFeedback("dismissed")} aria-label={`Dismiss ${name}`}>Dismiss</Button>
                </>
              )}
              <Link href={href} className={buttonClasses("secondary", "sm")} aria-label={`View ${name}`}>View</Link>
            </div>
          </div>
          <MatchReasons reasons={reasonsOf(r)} />
          <dl className="tabular mt-3 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3 lg:grid-cols-6">
            <div><dt className="text-xs text-muted">Stage</dt><dd className="text-ink">{r.stage ? humanize(r.stage) : NOT_AVAILABLE}</dd></div>
            <div><dt className="text-xs text-muted">Funding sought</dt><dd className="text-ink">{r.funding_sought == null ? NOT_AVAILABLE : formatCurrency(r.funding_sought)}</dd></div>
            <div><dt className="text-xs text-muted">Revenue{r.latest_year ? ` FY${r.latest_year}` : ""}</dt><dd className="text-ink">{r.latest_revenue == null ? NOT_AVAILABLE : formatCurrency(r.latest_revenue)}</dd></div>
            <div><dt className="text-xs text-muted">Revenue growth</dt><dd className="text-ink">{r.latest_growth_rate == null ? NOT_AVAILABLE : formatPercentage(r.latest_growth_rate)}</dd></div>
            <div><dt className="text-xs text-muted">Rating{r.rating_count ? ` (${r.rating_count})` : ""}</dt><dd className="text-ink"><RatingLabel value={r.average_rating} /></dd></div>
            <div><dt className="text-xs text-muted">Trust score</dt><dd className="text-ink">{r.trust_score == null ? NOT_AVAILABLE : `${r.trust_score} / 100`}</dd></div>
          </dl>
          <MatchFactors r={r} />
        </div>
      </div>
    </li>
  );
}

function SavedList() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["saved-businesses"], queryFn: () => engagementApi.savedBusinesses(1, 100) });
  const unsave = useMutation({
    mutationFn: (id: number) => engagementApi.unsaveBusiness(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["saved-businesses"] });
      qc.invalidateQueries({ queryKey: ["recommendations"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <QueryState
      query={q}
      loading={<RecSkeleton />}
      errorTitle="Could not load saved businesses"
      isEmpty={(d) => d.items.length === 0}
      empty={<EmptyState icon={Bookmark} title="No saved businesses" description="Use Save on a recommendation or business profile to keep it here." />}
    >
      {(d) => (
        <section aria-label="Saved businesses" className="rounded-lg border border-border bg-surface">
          <ul className="divide-y divide-border">
            {d.items.map((b) => (
              <li key={b.business_id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
                <div className="min-w-0">
                  <Link href={`/dashboard/businesses/${b.business_id}`} className="font-medium text-ink hover:underline">{b.name ?? `Business #${b.business_id}`}</Link>
                  <p className="text-sm text-muted">{[b.sector, b.tier ? humanize(b.tier) : null, b.trust_score != null ? `Trust ${b.trust_score} / 100` : null, b.average_rating ? `Rated ${b.average_rating.toFixed(1)} / 5` : null].filter(Boolean).join(" · ") || NOT_AVAILABLE}</p>
                </div>
                <Button size="sm" variant="secondary" loading={unsave.isPending && unsave.variables === b.business_id} onClick={() => unsave.mutate(b.business_id)}>Remove</Button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </QueryState>
  );
}

const DEFAULTS: Record<string, string> = { view: "recommended", dismissed: "", page: "1", q: "", sort: "match" };

/** Feed state lives in the address, so Back and reload keep it. */
function useFeedState() {
  const sp = useSearchParams();
  const get = (k: string) => sp.get(k) ?? DEFAULTS[k];
  const set = (patch: Record<string, string>) =>
    replaceQuery((next) => {
      for (const [k, v] of Object.entries({ page: "1", ...patch })) {
        if (v === DEFAULTS[k]) next.delete(k);
        else next.set(k, v);
      }
    });
  return {
    view: get("view") === "saved" ? ("saved" as const) : ("recommended" as const),
    showDismissed: get("dismissed") === "1",
    page: Math.max(1, Math.floor(Number(get("page"))) || 1),
    sort: get("sort"),
    urlSearch: get("q"),
    set,
  };
}

export default function RecommendationsPage() {
  return (
    <Suspense fallback={<RecSkeleton />}>
      <Feed />
    </Suspense>
  );
}

/** Real counts only; a count that has not loaded shows as unavailable rather than zero. */
function Counts({ matches }: { matches: number | undefined }) {
  const saved = useQuery({ queryKey: ["saved-businesses"], queryFn: () => engagementApi.savedBusinesses(1, 100) });
  const convs = useQuery({ queryKey: ["conversations"], queryFn: async () => toPage(await messagingApi.conversations(), 1, 100) });
  return (
    <div className="mt-4">
      <KpiGrid cols={3}>
        <KpiTile label="Matches for you" value={matches ?? null} />
        <KpiTile label="Saved businesses" value={saved.data?.items.length ?? null} />
        <KpiTile label="Unread messages" value={convs.data ? convs.data.items.reduce((n, c) => n + (c.unread_count ?? 0), 0) : null} href="/dashboard/messages" />
      </KpiGrid>
    </div>
  );
}

function Feed() {
  const qc = useQueryClient();
  const { view, showDismissed, page, sort, urlSearch, set } = useFeedState();
  const [selected, setSelected] = useState<number[]>([]);
  // The box is typed into locally; the address follows it.
  const [search, setSearch] = useState(urlSearch);
  useRememberList(useAuth().user?.user_id);
  const filtering = search.trim() !== "" || sort !== "match";
  const q = useQuery({
    queryKey: ["recommendations", page, SIZE, showDismissed, search.trim(), sort],
    queryFn: async () => toPage(await recommendationApi.list(page, SIZE, showDismissed, {
      q: search.trim() || undefined, sort, order: sort === "name" ? "asc" : "desc" }), page, SIZE),
    placeholderData: keepPreviousData,
  });
  const feedback = useMutation({
    mutationFn: async ({ id, f }: { id: number; f: Feedback }): Promise<unknown> => (f ? recommendationApi.setFeedback(id, f) : recommendationApi.clearFeedback(id)),
    onSuccess: (_d, v) => {
      toast.success(v.f === "dismissed" ? "Recommendation dismissed." : v.f === "saved" ? "Business saved." : "Feedback cleared.");
      qc.invalidateQueries({ queryKey: ["recommendations"] });
      qc.invalidateQueries({ queryKey: ["saved-businesses"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const prefs = useQuery({
    queryKey: ["investor", "me"],
    queryFn: async () => {
      try {
        return await investorApi.me();
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }
    },
  });
  const noProfile = (q.error instanceof ApiError && (q.error.status === 404 || q.error.status === 409)) || prefs.data === null;
  const p = prefs.data;
  const basedOn = p
    ? [
        p.sectors.length ? p.sectors.map(humanize).join(", ") : null,
        p.stages.length ? p.stages.map(humanize).join(", ") : null,
        p.ticket_min != null || p.ticket_max != null ? `${formatCurrency(p.ticket_min)} to ${formatCurrency(p.ticket_max)}` : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : null;

  const toggle = (id: number) =>
    setSelected((cur) => {
      if (cur.includes(id)) return cur.filter((x) => x !== id);
      if (cur.length >= MAX_COMPARE) {
        toast.error(`You can compare up to ${MAX_COMPARE} businesses.`);
        return cur;
      }
      return [...cur, id];
    });

  return (
    <>
      <PageHeader
        title="Discovery Feed"
        description={
          basedOn ? (
            <>
              Based on: {basedOn}{" "}
              <Link href="/dashboard/investor-profile" className="ml-1 font-medium text-primary hover:underline">Edit preferences</Link>
              <span className="mt-1 block">Match weighs sector (50%), stage (30%) and ticket fit (20%). Trust score (0 to 100) reflects document checks; Tier 1 is strongest.</span>
            </>
          ) : (
            "Businesses ranked by sector similarity, stage match and ticket-size compatibility with your preferences."
          )
        }
        tabs={
          !noProfile ? (
            <Tabs<"recommended" | "saved">
              label="Recommendation view"
              idBase="rec-view"
              value={view}
              onChange={(v) => set({ view: v })}
              items={[{ value: "recommended", label: "Recommended" }, { value: "saved", label: "Saved" }]}
            />
          ) : undefined
        }
        actions={
          !noProfile ? (
            <>
              <label className="flex items-center gap-2 text-sm text-ink-2">
                <input type="checkbox" className="size-4 accent-[var(--color-primary)]" checked={showDismissed} onChange={(e) => set({ dismissed: e.target.checked ? "1" : "" })} />
                Show dismissed
              </label>
              {q.dataUpdatedAt > 0 && (
                <span className="text-sm text-muted" aria-live="polite">Updated {formatRelativeTime(new Date(q.dataUpdatedAt))}</span>
              )}
              <Button variant="secondary" icon={<RefreshCw className="size-4" aria-hidden />} loading={q.isFetching && !q.isPending} loadingLabel="Refreshing" onClick={() => q.refetch()}>
                Refresh
              </Button>
            </>
          ) : undefined
        }
      />
      {!noProfile && <Counts matches={q.data?.total} />}
      {!noProfile && view === "recommended" && (
        <div className="my-4 flex flex-wrap items-end gap-3">
          <div className="min-w-48 flex-1">
            <Input label="Search matches" type="search" value={search} placeholder="Name or sector" onChange={(e) => { setSearch(e.target.value); set({ q: e.target.value }); }} />
          </div>
          <Select label="Sort by" value={sort} onChange={(e) => set({ sort: e.target.value })}
            options={[{ value: "match", label: "Match" }, { value: "trust_score", label: "Trust score" }, { value: "revenue", label: "Revenue" }, { value: "newest", label: "Date added" }, { value: "name", label: "Name" }]} />
          <p className="pb-2 text-sm text-muted" role="status">{q.data ? `${q.data.total} match(es)` : ""}</p>
          <Link href="/dashboard/discover" className={buttonClasses("ghost", "sm")}>More filters in Browse Businesses</Link>
        </div>
      )}
      {noProfile ? (
        <EmptyState
          icon={SlidersHorizontal}
          title="Set your investment preferences first"
          description="Personalised matches need your sectors, stages and investment range. Browsing, messages, settings and help work without them."
          action={
            <div className="flex flex-wrap justify-center gap-2">
              <Link href="/dashboard/investor-profile" className={buttonClasses("primary")}>Set investment preferences</Link>
              <Link href="/dashboard/discover" className={buttonClasses("secondary")}>Browse businesses</Link>
            </div>
          }
        />
      ) : view === "saved" ? (
        <SavedList />
      ) : q.isPending ? (
        <RecSkeleton />
      ) : q.isError ? (
        <ErrorState title="Could not load recommendations" error={q.error} onRetry={() => q.refetch()} />
      ) : q.data.items.length === 0 && filtering ? (
        <EmptyState icon={Compass} title="No match for this search" description="Clear the search to see all your matches."
          action={<Button variant="secondary" size="sm" onClick={() => { setSearch(""); set({ q: "", sort: "match" }); }}>Clear</Button>} />
      ) : q.data.items.length === 0 ? (
        <EmptyState
          icon={Compass}
          title="No matching businesses yet"
          description="Recommendations include verified businesses only. Broaden your sectors or stages to see more."
          action={<Link href="/dashboard/investor-profile" className={buttonClasses("secondary", "sm")}>Edit preferences</Link>}
        />
      ) : (
        <section aria-label="Recommended businesses" className="rounded-lg border border-border bg-surface">
          <ol className="divide-y divide-border" aria-busy={q.isFetching}>
            {q.data.items.map((r) => (
              <RecRow key={r.business_id} r={r} checked={selected.includes(r.business_id)} onCheck={() => toggle(r.business_id)}
                busy={feedback.isPending && feedback.variables?.id === r.business_id} onFeedback={(f) => feedback.mutate({ id: r.business_id, f })} />
            ))}
          </ol>
          <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={(n) => set({ page: String(n) })} />
        </section>
      )}
      {selected.length > 0 && (
        <div className="sticky bottom-0 z-10 -mx-4 mt-4 border-t border-border bg-surface px-4 py-3 shadow-md sm:mx-0 sm:rounded-lg sm:border">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-ink" role="status">
              <span className="tabular font-medium">{selected.length}</span> of {MAX_COMPARE} selected for comparison
            </p>
            <div className="flex gap-2">
              <Button variant="secondary" size="sm" onClick={() => setSelected([])}>Clear</Button>
              <Link
                href={`/dashboard/compare?ids=${selected.join(",")}`}
                className={buttonClasses("primary", "sm")}
                aria-disabled={selected.length < 2}
                onClick={(e) => {
                  if (selected.length < 2) {
                    e.preventDefault();
                    toast.error("Select at least two businesses to compare.");
                  }
                }}
              >
                Compare
              </Link>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
