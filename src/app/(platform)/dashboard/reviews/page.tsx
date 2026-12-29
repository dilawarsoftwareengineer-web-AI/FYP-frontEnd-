"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { MessageSquare, Star } from "lucide-react";
import { businessApi } from "@/lib/api/endpoints";
import { Pagination } from "@/components/shared/misc";
import { useAuth } from "@/providers/auth-provider";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { CompactSelect, KpiGrid, KpiTile, PageHeader } from "@/components/shared/misc";
import { EmptyState, ErrorState, KpiSkeleton, LoadingBlock } from "@/components/shared/states";
import { buttonClasses } from "@/components/ui/button";
import { formatDate } from "@/lib/utils";
import { ReportReviewButton } from "@/components/reviews/report-review-button";

function Stars({ value }: { value: number }) {
  return (
    <span className="inline-flex items-center gap-0.5" aria-hidden>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star key={n} className={n <= Math.round(value) ? "size-3.5 fill-ink-2 text-ink-2" : "size-3.5 text-faint"} strokeWidth={1.75} />
      ))}
    </span>
  );
}

type Sort = "newest" | "oldest" | "highest" | "lowest";

function BusinessReviews({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["reviews", businessId], queryFn: () => businessApi.reviews(businessId) });
  const [rating, setRating] = useState("");
  const [sort, setSort] = useState<Sort>("newest");
  const rows = useMemo(() => {
    const list = [...(q.data?.reviews ?? [])].filter((r) => !rating || r.stars === Number(rating));
    list.sort((a, b) =>
      sort === "newest" ? b.created_at.localeCompare(a.created_at)
      : sort === "oldest" ? a.created_at.localeCompare(b.created_at)
      : sort === "highest" ? b.stars - a.stars
      : a.stars - b.stars,
    );
    return list;
  }, [q.data, rating, sort]);

  if (q.isPending) return <div className="space-y-4"><KpiSkeleton count={2} /><LoadingBlock rows={4} label="Loading reviews" /></div>;
  if (q.isError) return <ErrorState title="Could not load reviews" error={q.error} onRetry={() => q.refetch()} />;
  const d = q.data;
  const total = d.reviews.length;
  return (
    <div className="space-y-4">
      <KpiGrid cols={3}>
        <KpiTile label="Average rating" value={typeof d.average === "number" ? d.average.toFixed(1) : null} suffix={typeof d.average === "number" ? "/ 5" : undefined} hint={typeof d.average !== "number" ? "No approved reviews yet" : undefined} />
        <KpiTile label="Approved reviews" value={total} />
      </KpiGrid>
      {total > 0 && (
        <section aria-labelledby="rating-spread" className="rounded-lg border border-border bg-surface p-4 sm:p-5">
          <h2 id="rating-spread" className="text-md font-semibold text-ink">Rating distribution</h2>
          <dl className="mt-3 max-w-md space-y-1.5">
            {[5, 4, 3, 2, 1].map((n) => {
              const count = d.reviews.filter((r) => r.stars === n).length;
              return (
                <div key={n} className="grid grid-cols-[3rem_minmax(0,1fr)_2rem] items-center gap-3 text-sm">
                  <dt className="tabular text-muted">{n} / 5</dt>
                  <dd aria-hidden className="h-2 overflow-hidden rounded-full bg-hover"><span className="block h-full rounded-full bg-primary" style={{ width: `${(count / total) * 100}%` }} /></dd>
                  <dd className="tabular text-right text-ink">{count}</dd>
                </div>
              );
            })}
          </dl>
        </section>
      )}
      {total === 0 ? (
        <EmptyState icon={MessageSquare} title="No approved reviews yet" description="Reviews from investors appear here after moderation." />
      ) : (
        <section className="rounded-lg border border-border bg-surface" aria-labelledby="reviews-list">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-5">
            <h2 id="reviews-list" className="text-md font-semibold text-ink">
              Reviews <span className="tabular font-normal text-muted">({rows.length}{rows.length !== total ? ` of ${total}` : ""})</span>
            </h2>
            <div className="flex flex-wrap items-center gap-3">
              <CompactSelect
                label="Rating"
                value={rating}
                onChange={setRating}
                options={[{ value: "", label: "All ratings" }, ...[5, 4, 3, 2, 1].map((n) => ({ value: String(n), label: `${n} / 5` }))]}
              />
              <CompactSelect
                label="Sort"
                value={sort}
                onChange={(v) => setSort(v as Sort)}
                options={[
                  { value: "newest", label: "Newest" },
                  { value: "oldest", label: "Oldest" },
                  { value: "highest", label: "Highest rating" },
                  { value: "lowest", label: "Lowest rating" },
                ]}
              />
            </div>
          </div>
          {rows.length === 0 ? (
            <EmptyState bordered={false} title="No reviews with this rating" action={<button type="button" className={buttonClasses("secondary", "sm")} onClick={() => setRating("")}>Show all ratings</button>} />
          ) : (
            <ul className="divide-y divide-border">
              {rows.map((r) => (
                <li key={r.review_id} className="px-4 py-4 sm:px-5">
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="tabular text-sm font-semibold text-ink">{r.stars} / 5</span>
                    <Stars value={r.stars} />
                    <span className="text-sm text-ink-2">{r.investor_name ?? "Investor"}</span>
                    <span className="text-xs text-muted sm:ml-auto"><time dateTime={r.created_at}>{formatDate(r.created_at)}</time></span>
                  </div>
                  <p className="mt-2 max-w-3xl whitespace-pre-line text-sm text-ink">{r.text}</p>
                  <div className="mt-2"><ReportReviewButton reviewId={r.review_id} /></div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  );
}

const STATUS_LABEL: Record<string, string> = { pending: "Pending moderation", approved: "Published", rejected: "Rejected" };

function MyReviews() {
  const [page, setPage] = useState(1);
  const size = 20;
  const q = useQuery({ queryKey: ["my-reviews", page], queryFn: () => businessApi.myReviews(page, size) });
  if (q.isPending) return <LoadingBlock rows={4} label="Loading your reviews" />;
  if (q.isError) return <ErrorState title="Could not load your reviews" error={q.error} onRetry={() => q.refetch()} />;
  if (q.data.items.length === 0)
    return (
      <EmptyState
        icon={MessageSquare}
        title="You have not rated any businesses yet"
        description="Open a business from your recommendations or search results and choose Rate this business."
        action={<Link href="/dashboard/discover" className={buttonClasses("primary")}>Discover businesses</Link>}
      />
    );
  return (
    <section className="rounded-lg border border-border bg-surface" aria-labelledby="my-reviews">
      <h2 id="my-reviews" className="border-b border-border px-4 py-3 text-md font-semibold text-ink sm:px-5">
        Your ratings <span className="tabular font-normal text-muted">({q.data.total})</span>
      </h2>
      <ul className="divide-y divide-border">
        {q.data.items.map((r) => (
          <li key={r.rating_id} className="px-4 py-4 sm:px-5">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <Link href={`/dashboard/businesses/${r.business_id}`} className="text-sm font-semibold text-ink hover:underline">
                {r.business_name ?? `Business #${r.business_id}`}
              </Link>
              <span className="tabular text-sm text-ink">{r.stars} / 5</span>
              <Stars value={r.stars} />
              {r.review && (
                <span className="text-xs font-medium text-muted sm:ml-auto">
                  {STATUS_LABEL[r.review.status] ?? r.review.status} · <time dateTime={r.review.created_at}>{formatDate(r.review.created_at)}</time>
                </span>
              )}
            </div>
            {r.review ? (
              <p className="mt-2 max-w-3xl whitespace-pre-line text-sm text-ink">{r.review.text}</p>
            ) : (
              <p className="mt-2 text-sm text-muted">Rating only, no written review.</p>
            )}
          </li>
        ))}
      </ul>
      <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} />
    </section>
  );
}

export default function ReviewsPage() {
  const { user } = useAuth();
  const biz = useMyBusiness();
  if (user?.role === "investor") {
    return (
      <>
        <PageHeader title="Reviews" description="Rate businesses you have engaged with. Reviews are published after moderation (FR-11.1–11.3)." />
        <MyReviews />
      </>
    );
  }
  return (
    <>
      <PageHeader title="Ratings and reviews" description="Approved investor reviews of your business." />
      {biz.isPending ? (
        <KpiSkeleton count={2} />
      ) : biz.isError ? (
        <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />
      ) : biz.data ? (
        <BusinessReviews businessId={biz.data.business_id} />
      ) : (
        <EmptyState
          title="Create your business profile first"
          description="Investors can review your business once it has a profile."
          action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
        />
      )}
    </>
  );
}
