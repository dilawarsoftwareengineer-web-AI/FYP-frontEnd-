"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { businessApi } from "@/lib/api/endpoints";
import { useAuth } from "@/providers/auth-provider";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { PageHeader, Stat } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock, QueryState } from "@/components/shared/states";
import { buttonClasses } from "@/components/ui/button";
import { formatDate, NOT_AVAILABLE } from "@/lib/utils";

function BusinessReviews({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["reviews", businessId], queryFn: () => businessApi.reviews(businessId) });
  return (
    <QueryState query={q}>
      {(d) => (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <Stat label="Average rating" value={typeof d.average === "number" ? `${d.average.toFixed(1)} / 5` : NOT_AVAILABLE} />
            <Stat label="Approved reviews" value={d.reviews.length} />
          </div>
          {d.reviews.length === 0 ? (
            <EmptyState title="No approved reviews yet" description="Reviews from investors appear here after moderation." />
          ) : (
            <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
              {d.reviews.map((r) => (
                <li key={r.review_id} className="px-4 py-3">
                  <p className="text-sm font-medium"><span className="tabular">{r.stars}/5</span> · {r.investor_name ?? "Investor"}</p>
                  <p className="mt-1 text-sm">{r.text}</p>
                  <p className="mt-1 text-xs text-muted">{formatDate(r.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </QueryState>
  );
}

export default function ReviewsPage() {
  const { user } = useAuth();
  const biz = useMyBusiness();
  if (user?.role === "investor") {
    return (
      <>
        <PageHeader title="Reviews" description="Rate businesses you have engaged with. Reviews are published after moderation (FR-11.1–11.3)." />
        <EmptyState
          title="Write a review from a business page"
          description="Open a business from your recommendations or search results and choose Rate this business."
          action={<Link href="/dashboard/discover" className={buttonClasses("primary")}>Discover businesses</Link>}
        />
      </>
    );
  }
  return (
    <>
      <PageHeader title="Ratings and Reviews" description="Approved investor reviews of your business." />
      {biz.isPending ? <LoadingBlock /> : biz.isError ? <ErrorState error={biz.error} onRetry={() => biz.refetch()} /> : biz.data ? <BusinessReviews businessId={biz.data.business_id} /> : <EmptyState title="Create your business profile first" />}
    </>
  );
}
