"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Compass, MessagesSquare, SlidersHorizontal } from "lucide-react";
import { investorApi, messagingApi, recommendationApi, toPage } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { KpiGrid, KpiTile } from "@/components/shared/misc";
import { EmptyState, ErrorState, KpiSkeleton, LoadingBlock, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { cn, formatCompactCurrency, formatRelativeTime, humanize, NOT_AVAILABLE } from "@/lib/utils";
import { MatchBar, MatchReasons, reasonsOf } from "../recommendations/match";

export function InvestorOverview() {
  const profile = useQuery({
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
  const recs = useQuery({
    queryKey: ["recommendations", 1, 5],
    queryFn: async () => toPage(await recommendationApi.list(1, 5), 1, 5),
    enabled: !!profile.data,
  });
  const convs = useQuery({ queryKey: ["conversations"], queryFn: () => messagingApi.conversations(), enabled: !!profile.data });
  const portfolio = useQuery({ queryKey: ["portfolio"], queryFn: () => investorApi.portfolio(), enabled: !!profile.data });

  if (profile.isPending) {
    return (
      <div className="space-y-6">
        <KpiSkeleton count={4} />
        <LoadingBlock rows={4} label="Loading overview" />
      </div>
    );
  }
  if (profile.isError) return <ErrorState title="Could not load your investor profile" error={profile.error} onRetry={() => profile.refetch()} />;
  if (!profile.data) {
    return (
      <EmptyState
        icon={SlidersHorizontal}
        title="Set your investment preferences"
        description="Recommendations are based on your sectors, stages and ticket size."
        action={<Link href="/dashboard/investor-profile" className={buttonClasses("primary")}>Set preferences</Link>}
      />
    );
  }
  const p = profile.data;
  const unread = convs.data?.items.reduce((n, c) => n + (c.unread_count ?? 0), 0);
  const recent = convs.data?.items
    .slice()
    .sort((a, b) => (b.last_message_at ?? b.created_at).localeCompare(a.last_message_at ?? a.created_at))
    .slice(0, 4);

  return (
    <div className="space-y-6">
      <KpiGrid cols={4}>
        <KpiTile
          label="Matches"
          value={recs.isSuccess ? recs.data.total : recs.isError ? null : "..."}
          hint={recs.isError ? "Could not load recommendations" : "Businesses matching your preferences"}
          href="/dashboard/recommendations"
        />
        <KpiTile
          label="Ticket range"
          value={p.ticket_min == null && p.ticket_max == null ? null : `${formatCompactCurrency(p.ticket_min)} to ${formatCompactCurrency(p.ticket_max)}`}
          hint={p.sectors.length ? `${p.sectors.length} sector${p.sectors.length === 1 ? "" : "s"}: ${p.sectors.map(humanize).join(", ")}` : "No sectors selected"}
        />
        <KpiTile
          label="Unread messages"
          value={convs.isSuccess ? unread : convs.isError ? null : "..."}
          hint={convs.isError ? "Could not load conversations" : undefined}
          href="/dashboard/messages"
        />
        <KpiTile
          label="Portfolio entries"
          value={portfolio.isSuccess ? portfolio.data.length : portfolio.isError ? null : "..."}
          hint={`Profile ${p.visibility === "hidden" ? "hidden" : "visible to verified businesses"}`}
          href="/dashboard/portfolio"
        />
      </KpiGrid>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <Card aria-labelledby="ov-recs">
          <CardHeader
            titleId="ov-recs"
            title="Top recommendations"
            actions={<Link href="/dashboard/recommendations" className={buttonClasses("ghost", "sm")}>View all</Link>}
          />
          <QueryState
            query={recs}
            errorTitle="Could not load recommendations"
            isEmpty={(d) => d.items.length === 0}
            empty={
              <EmptyState
                bordered={false}
                icon={Compass}
                title="No recommendations yet"
                description="Recommendations appear once verified businesses match your preferences."
                action={<Link href="/dashboard/discover" className={buttonClasses("secondary", "sm")}>Discover businesses</Link>}
              />
            }
          >
            {(d) => (
              <ol className="divide-y divide-border border-t border-border">
                {d.items.map((r) => (
                  <li key={r.business_id} className="px-5 py-3.5">
                    <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                      <div className="min-w-0">
                        <Link href={`/dashboard/businesses/${r.business_id}`} className="font-medium text-ink hover:underline">
                          {r.name ?? `Business #${r.business_id}`}
                        </Link>
                        <p className="text-sm text-muted">{[r.sector, r.tier ? `Tier ${r.tier}` : null].filter(Boolean).join(" · ") || NOT_AVAILABLE}</p>
                      </div>
                      <MatchBar score={r.score} />
                    </div>
                    <MatchReasons reasons={reasonsOf(r).slice(0, 2)} />
                  </li>
                ))}
              </ol>
            )}
          </QueryState>
        </Card>

        <Card aria-labelledby="ov-msgs">
          <CardHeader titleId="ov-msgs" title="Recent messages" actions={<Link href="/dashboard/messages" className={buttonClasses("ghost", "sm")}>View all</Link>} />
          {convs.isPending ? (
            <CardContent><LoadingBlock rows={3} label="Loading messages" /></CardContent>
          ) : convs.isError ? (
            <CardContent><ErrorState title="Could not load messages" error={convs.error} onRetry={() => convs.refetch()} /></CardContent>
          ) : !recent || recent.length === 0 ? (
            <EmptyState bordered={false} icon={MessagesSquare} title="No conversations yet" description="Request an introduction from a business page to start a conversation." />
          ) : (
            <ul className="divide-y divide-border border-t border-border">
              {recent.map((c) => {
                const isUnread = (c.unread_count ?? 0) > 0;
                return (
                  <li key={c.conv_id}>
                    <Link href={`/dashboard/messages/${c.conv_id}`} className="block px-5 py-3 hover:bg-hover">
                      <div className="flex items-baseline justify-between gap-2">
                        <span className={cn("flex min-w-0 items-center gap-2 text-sm text-ink", isUnread && "font-semibold")}>
                          {isUnread && <span className="size-2 shrink-0 rounded-full bg-primary" aria-hidden />}
                          <span className="truncate">{c.counterpart_name ?? `Conversation ${c.conv_id}`}</span>
                          {isUnread && <span className="sr-only">, unread</span>}
                        </span>
                        {c.last_message_at && <span className="tabular shrink-0 text-xs text-muted">{formatRelativeTime(c.last_message_at)}</span>}
                      </div>
                      {c.last_message && <p className="mt-0.5 truncate text-sm text-muted">{c.last_message}</p>}
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
