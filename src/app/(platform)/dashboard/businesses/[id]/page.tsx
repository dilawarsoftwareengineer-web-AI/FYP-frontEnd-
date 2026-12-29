"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Bookmark, BookmarkCheck, Building2, MessageSquare, Star } from "lucide-react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { businessApi, engagementApi, messagingApi } from "@/lib/api/endpoints";
import { lastList } from "@/lib/list-return";
import { ReportReviewButton } from "@/components/reviews/report-review-button";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { KpiGrid, KpiTile, PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton, LoadingBlock, QueryState, Skeleton } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button, buttonClasses } from "@/components/ui/button";
import { Tabs, tabId, tabPanelId } from "@/components/ui/tabs";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { AnalyticsPanel } from "@/components/business/analytics-panel";
import { AdminVersionHistory } from "@/components/business/admin-version-history";
import { VerificationSummaryCard } from "@/components/verification/labels";
import { formatCurrency, formatDate, humanize, NOT_AVAILABLE } from "@/lib/utils";

function ReviewDialog({ businessId, onClose }: { businessId: number; onClose: () => void }) {
  const [stars, setStars] = useState(0);
  const [text, setText] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const qc = useQueryClient();
  const m = useMutation({
    mutationFn: () => businessApi.submitReview(businessId, stars, text.trim()),
    onSuccess: () => {
      toast.success("Review submitted. It will appear after moderation.");
      qc.invalidateQueries({ queryKey: ["reviews", businessId] });
      onClose();
    },
    onError: (e) => setErr(e instanceof ApiError && e.status === 403 ? "You can only review businesses you have interacted with." : errorMessage(e)),
  });
  return (
    <Dialog
      open
      onClose={onClose}
      size="form"
      title="Rate this business"
      description="Reviews are moderated before publication."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button
            loading={m.isPending}
            onClick={() => {
              if (stars < 1) return setErr("Select a rating from 1 to 5.");
              if (text.trim().length < 10) return setErr("Write at least 10 characters.");
              setErr(null);
              m.mutate();
            }}
          >
            Submit review
          </Button>
        </>
      }
    >
      <fieldset className="mb-3">
        <legend className="mb-2 text-sm font-medium text-ink">Rating out of 5</legend>
        <div className="flex gap-2">
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n} className={`inline-flex size-10 cursor-pointer items-center justify-center rounded-md border text-sm font-medium has-[:focus-visible]:ring-3 has-[:focus-visible]:ring-primary/25 ${stars === n ? "border-primary bg-primary-subtle text-ink" : "border-border-strong text-ink-2 hover:bg-hover"}`}>
              <input type="radio" name="stars" className="sr-only" aria-label={`${n} out of 5`} checked={stars === n} onChange={() => setStars(n)} />
              {n}
            </label>
          ))}
        </div>
      </fieldset>
      <Textarea label="Review" value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} />
      {err && <InlineAlert className="mt-3">{err}</InlineAlert>}
    </Dialog>
  );
}

type TabKey = "overview" | "financials" | "funding" | "verification" | "predictions" | "reviews" | "history";

export default function BusinessDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const businessId = Number(id);
  const { user } = useAuth();
  const router = useRouter();
  const [reviewing, setReviewing] = useState(false);
  const [tab, setTab] = useState<TabKey>("overview");
  const valid = Number.isInteger(businessId) && businessId > 0;
  const biz = useQuery({ queryKey: ["business", businessId], queryFn: () => businessApi.get(businessId), enabled: valid });
  const reviews = useQuery({ queryKey: ["reviews", businessId], queryFn: () => businessApi.reviews(businessId), enabled: valid });
  const qc = useQueryClient();
  const saved = useQuery({
    queryKey: ["saved-businesses"],
    queryFn: () => engagementApi.savedBusinesses(1, 100),
    enabled: valid && user?.role === "investor",
  });
  const isSaved = !!saved.data?.items.some((s) => s.business_id === businessId);
  const save = useMutation({
    mutationFn: async (): Promise<unknown> => (isSaved ? engagementApi.unsaveBusiness(businessId) : engagementApi.saveBusiness(businessId)),
    onSuccess: () => {
      toast.success(isSaved ? "Removed from saved businesses." : "Business saved.");
      qc.invalidateQueries({ queryKey: ["saved-businesses"] });
      qc.invalidateQueries({ queryKey: ["recommendations"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const intro = useMutation({
    mutationFn: () => messagingApi.requestIntroduction(businessId),
    onSuccess: () => toast.success("Introduction requested. You can message the business once it accepts."),
    onError: (e) => toast.error(e instanceof ApiError && e.code === "duplicate_introduction" ? "You have already requested an introduction to this business." : errorMessage(e)),
  });
  const chat = useMutation({
    mutationFn: () => messagingApi.open(biz.data!.user_id ?? businessId),
    onSuccess: (r) => router.push(`/dashboard/messages/${r.conv_id}`),
    onError: (e) => toast.error(e instanceof ApiError && e.status === 403 ? "You can message a business once you are matched or it accepts your introduction request." : errorMessage(e)),
  });

  const notFound = !valid || (biz.error instanceof ApiError && biz.error.status === 404);
  if (notFound) {
    return (
      <>
        <PageHeader title="Business not found" breadcrumbs={[{ label: "Discover", href: "/dashboard/discover" }, { label: "Not found" }]} />
        <EmptyState
          icon={Building2}
          title="This business does not exist or is no longer listed"
          action={<Link href="/dashboard/discover" className={buttonClasses("secondary", "sm")}>Back to Discover</Link>}
        />
      </>
    );
  }
  if (biz.isPending) {
    return (
      <div className="space-y-6" role="status" aria-label="Loading business">
        <div className="space-y-2 pb-5">
          <Skeleton className="h-3 w-40" />
          <Skeleton className="h-6 w-72" />
          <Skeleton className="h-3 w-56" />
        </div>
        <KpiSkeleton count={4} />
        <LoadingBlock rows={4} />
      </div>
    );
  }
  if (biz.isError) return <ErrorState title="Could not load this business" error={biz.error} onRetry={() => biz.refetch()} />;

  const b = biz.data;
  const reviewCount = reviews.data?.reviews.length;
  const meta = [b.sector, b.location, humanize(b.business_type), b.year_established ? `Established ${b.year_established}` : null].filter(Boolean).join(" · ");
  const investor = user?.role === "investor";
  const admin = user?.role === "admin";
  const directory = admin
    ? { label: "Businesses", href: "/dashboard/admin/businesses" }
    : ((investor ? lastList(user?.user_id) : null) ?? { label: "Discovery", href: "/dashboard/discover" });

  return (
    <>
      <PageHeader
        breadcrumbs={[directory, { label: b.name }]}
        title={b.name}
        badge={<span className="flex items-center gap-2"><VerificationBadge badge={b.badge} /><TierBadge tier={b.tier} /></span>}
        meta={meta || NOT_AVAILABLE}
        actions={
          investor ? (
            <>
              <Button variant="ghost" aria-pressed={isSaved} loading={save.isPending} onClick={() => save.mutate()}
                icon={isSaved ? <BookmarkCheck className="size-4" aria-hidden /> : <Bookmark className="size-4" aria-hidden />}>
                {isSaved ? "Saved" : "Save"}
              </Button>
              <Link href={`/dashboard/compare?ids=${businessId}`} className={buttonClasses("ghost")}>Add to compare</Link>
              <Button variant="secondary" onClick={() => setReviewing(true)}>Rate</Button>
              <Button variant="secondary" onClick={() => intro.mutate()} loading={intro.isPending} loadingLabel="Requesting">Request introduction</Button>
              <Button icon={<MessageSquare className="size-4" aria-hidden />} onClick={() => chat.mutate()} loading={chat.isPending} loadingLabel="Opening">Message</Button>
            </>
          ) : admin ? (
            <Link href={`/dashboard/admin/verification?business=${businessId}`} className={buttonClasses("secondary")}>Review documents</Link>
          ) : undefined
        }
        tabs={
          <Tabs
            label="Business sections"
            idBase="biz"
            panels
            value={tab}
            onChange={setTab}
            items={[
              { value: "overview", label: "Overview" },
              { value: "financials", label: "Financials" },
              { value: "funding", label: "Funding" },
              { value: "verification", label: "Verification" },
              { value: "predictions", label: "AI insights" },
              { value: "reviews", label: "Reviews", count: reviewCount ?? null },
              ...(admin ? [{ value: "history" as const, label: "Version history" }] : []),
            ]}
          />
        }
      />
      <div role="tabpanel" id={tabPanelId("biz", tab)} aria-labelledby={tabId("biz", tab)} className="space-y-6 pt-6">
        {user?.role === "business" && b.user_id === user.user_id && (
          <InlineAlert tone="info" title="This is your profile preview." role="status" />
        )}
        {tab === "overview" && (
          <>
            <KpiGrid cols={4}>
              <KpiTile label="Trust score" value={b.trust_score ?? null} suffix={b.trust_score != null ? "/ 100" : undefined} hint={b.trust_score == null ? "No verified documents yet" : "From document verification"} />
              <KpiTile label="Tier" value={b.tier ? humanize(b.tier) : null} />
              <KpiTile label="Funding sought" value={b.funding_sought == null ? null : formatCurrency(b.funding_sought)} />
              <KpiTile
                label="Average rating"
                value={reviews.data?.average == null ? null : reviews.data.average.toFixed(1)}
                suffix={reviews.data?.average != null ? "/ 5" : undefined}
                hint={reviews.data ? `${reviews.data.reviews.length} approved reviews` : undefined}
              />
            </KpiGrid>
            <Card aria-labelledby="biz-about">
              <CardHeader titleId="biz-about" title="About" />
              <CardContent>
                {b.description ? (
                  <p className="max-w-3xl whitespace-pre-line text-sm text-ink-2">{b.description}</p>
                ) : (
                  <p className="text-sm text-muted">This business has not added a description yet.</p>
                )}
              </CardContent>
            </Card>
          </>
        )}
        {tab === "financials" && <AnalyticsPanel businessId={businessId} show="financials" />}
        {tab === "funding" && (
          <Card aria-labelledby="biz-funding">
            <CardHeader titleId="biz-funding" title="Funding need" description="As stated by the business. Venture Bridge does not process payments or guarantee funding." />
            <CardContent>
              <dl className="grid gap-4 text-sm sm:grid-cols-3">
                <div><dt className="text-muted">Funding sought</dt><dd className="tabular text-lg font-semibold text-ink">{b.funding_sought == null ? NOT_AVAILABLE : formatCurrency(b.funding_sought)}</dd></div>
                <div><dt className="text-muted">Business type</dt><dd className="text-ink">{humanize(b.business_type)}</dd></div>
                <div><dt className="text-muted">Year established</dt><dd className="tabular text-ink">{b.year_established ?? NOT_AVAILABLE}</dd></div>
              </dl>
            </CardContent>
          </Card>
        )}
        {tab === "verification" && <VerificationSummaryCard businessId={businessId} />}
        {tab === "history" && admin && <AdminVersionHistory businessId={businessId} />}
        {tab === "predictions" && <AnalyticsPanel businessId={businessId} show="predictions" />}
        {tab === "reviews" && (
          <Card aria-labelledby="biz-reviews">
            <CardHeader
              titleId="biz-reviews"
              title="Ratings and reviews"
              description={reviews.data ? `Average ${reviews.data.average?.toFixed(1) ?? NOT_AVAILABLE} / 5 from ${reviews.data.reviews.length} approved reviews` : undefined}
              actions={investor ? <Button variant="secondary" size="sm" onClick={() => setReviewing(true)}>Rate this business</Button> : undefined}
            />
            <CardContent>
              <QueryState
                query={reviews}
                errorTitle="Could not load reviews"
                isEmpty={(r) => r.reviews.length === 0}
                empty={<EmptyState bordered={false} icon={Star} title="No approved reviews yet" description="Reviews appear here after moderation." />}
              >
                {(r) => (
                  <ul className="divide-y divide-border">
                    {r.reviews.map((rv) => (
                      <li key={rv.review_id} className="py-4 first:pt-0 last:pb-0">
                        <p className="text-sm text-ink">
                          <span className="tabular font-semibold">{rv.stars} / 5</span>
                          <span className="text-muted"> · {rv.investor_name ?? "Investor"} · </span>
                          <time className="tabular text-muted" dateTime={rv.created_at}>{formatDate(rv.created_at)}</time>
                        </p>
                        <p className="mt-1 whitespace-pre-line text-sm text-ink-2">{rv.text}</p>
                        {user && user.role !== "admin" && <div className="mt-2"><ReportReviewButton reviewId={rv.review_id} /></div>}
                      </li>
                    ))}
                  </ul>
                )}
              </QueryState>
            </CardContent>
          </Card>
        )}
      </div>
      {reviewing && <ReviewDialog businessId={businessId} onClose={() => setReviewing(false)} />}
    </>
  );
}
