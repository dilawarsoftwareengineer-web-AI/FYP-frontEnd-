"use client";

import { use, useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { businessApi, messagingApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { PageHeader, Stat, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { AnalyticsPanel } from "@/components/business/analytics-panel";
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
        <legend className="mb-1 text-sm font-medium">Rating</legend>
        <div className="flex gap-1" role="radiogroup">
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n} className={`cursor-pointer rounded-md border px-3 py-1.5 text-sm ${stars === n ? "border-primary bg-primary/5" : "border-border"}`}>
              <input type="radio" name="stars" className="sr-only" checked={stars === n} onChange={() => setStars(n)} />
              {n}
            </label>
          ))}
        </div>
      </fieldset>
      <Textarea label="Review" value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} />
      {err && <p role="alert" className="mt-2 text-sm text-danger">{err}</p>}
    </Dialog>
  );
}

export default function BusinessDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const businessId = Number(id);
  const { user } = useAuth();
  const router = useRouter();
  const [reviewing, setReviewing] = useState(false);
  const biz = useQuery({ queryKey: ["business", businessId], queryFn: () => businessApi.get(businessId) });
  const reviews = useQuery({ queryKey: ["reviews", businessId], queryFn: () => businessApi.reviews(businessId) });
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

  return (
    <QueryState query={biz}>
      {(b) => (
        <>
          <PageHeader
            title={b.name}
            description={`${b.sector} · ${humanize(b.business_type)} · Established ${b.year_established ?? NOT_AVAILABLE}`}
            actions={
              user?.role === "investor" ? (
                <>
                  <Button variant="secondary" onClick={() => setReviewing(true)}>Rate this business</Button>
                  <Button variant="secondary" onClick={() => intro.mutate()} loading={intro.isPending}>Request introduction</Button>
                  <Button onClick={() => chat.mutate()} loading={chat.isPending}>Send message</Button>
                </>
              ) : undefined
            }
          />
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat label="Badge" value={<VerificationBadge badge={b.badge} />} />
              <Stat label="Trust Score" value={b.trust_score ?? NOT_AVAILABLE} />
              <Stat label="Tier" value={<TierBadge tier={b.tier} />} />
              <Stat label="Funding sought" value={formatCurrency(b.funding_sought)} />
            </div>
            {b.description && (
              <Card>
                <CardHeader title="About" />
                <CardContent><p className="whitespace-pre-line text-sm">{b.description}</p></CardContent>
              </Card>
            )}
            <AnalyticsPanel businessId={businessId} />
            <Card>
              <CardHeader
                title="Ratings and reviews"
                description={reviews.data ? `Average ${reviews.data.average?.toFixed(1) ?? NOT_AVAILABLE} from ${reviews.data.reviews.length} approved reviews` : undefined}
              />
              <CardContent>
                <QueryState query={reviews} isEmpty={(r) => r.reviews.length === 0} empty={<EmptyState title="No approved reviews yet" />}>
                  {(r) => (
                    <ul className="divide-y divide-border">
                      {r.reviews.map((rv) => (
                        <li key={rv.review_id} className="py-3">
                          <p className="text-sm font-medium"><span className="tabular">{rv.stars}/5</span> · {rv.investor_name ?? "Investor"}</p>
                          <p className="mt-1 text-sm">{rv.text}</p>
                          <p className="mt-1 text-xs text-muted">{formatDate(rv.created_at)}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </QueryState>
              </CardContent>
            </Card>
          </div>
          {reviewing && <ReviewDialog businessId={businessId} onClose={() => setReviewing(false)} />}
        </>
      )}
    </QueryState>
  );
}
