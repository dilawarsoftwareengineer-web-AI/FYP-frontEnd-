"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Circle } from "lucide-react";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { businessApi, messagingApi, verificationApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { KpiGrid, KpiTile, PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, KpiSkeleton, LoadingBlock } from "@/components/shared/states";
import { ChartPanel } from "@/components/charts/chart";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { formatCompactCurrency, formatRatio, formatRelativeTime, humanize } from "@/lib/utils";

const notFound = (e: unknown) => e instanceof ApiError && e.status === 404;
const noRetry404 = (n: number, e: unknown) => !notFound(e) && n < 2;
const BAD_DOC = new Set(["rejected", "unreadable", "failed"]);

/** Business overview (spec 4.3). Uses only real API data; unknown values render "Not available". */
export function BusinessOverview() {
  const biz = useMyBusiness();
  const id = biz.data?.business_id;
  const analytics = useQuery({ queryKey: ["analytics", id], queryFn: () => businessApi.analytics(id!), enabled: !!id, retry: noRetry404 });
  const financials = useQuery({ queryKey: ["business", "financials"], queryFn: () => businessApi.financials(), enabled: !!id });
  const verification = useQuery({ queryKey: ["verification", "status"], queryFn: () => verificationApi.status(), enabled: !!id });
  const chart = useQuery({
    queryKey: ["chart", id, "revenue"],
    queryFn: () => businessApi.chart(id!, "revenue"),
    enabled: !!id && (financials.data?.length ?? 0) > 0,
    retry: noRetry404,
  });
  const convs = useQuery({ queryKey: ["conversations"], queryFn: () => messagingApi.conversations(), enabled: !!id });

  const header = (sub?: React.ReactNode, b?: { name: string }) => (
    <PageHeader
      title="Overview"
      description={sub ?? (b ? b.name : "Your profile, verification and analytics at a glance.")}
      actions={
        b ? (
          <>
            <Link href="/dashboard/financials" className={buttonClasses("secondary")}>Update financials</Link>
            <Link href="/dashboard/verification" className={buttonClasses("primary")}>Upload document</Link>
          </>
        ) : undefined
      }
    />
  );

  if (biz.isPending) return <>{header()}<KpiSkeleton count={4} /></>;
  if (biz.isError) return <>{header()}<ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} /></>;
  const b = biz.data;
  if (!b) {
    return (
      <>
        {header()}
        <EmptyState
          title="Complete your business profile"
          description="Investors can only discover your business after you create a profile and add financial records."
          action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
        />
      </>
    );
  }

  const a = analytics.data;
  const docs = verification.data?.documents ?? [];
  const latestByType = new Map<string, (typeof docs)[number]>();
  for (const d of [...docs].sort((x, y) => x.uploaded_at.localeCompare(y.uploaded_at))) latestByType.set(d.doc_type, d);
  const badDocs = [...latestByType.values()].filter((d) => BAD_DOC.has(d.status)).length;
  const years = financials.data?.length ?? 0;

  const steps: { done: boolean; label: string; href: string }[] = [
    { done: !!(b.name && b.sector && b.year_established && b.funding_sought && b.description && b.location), label: "Complete every profile field", href: "/dashboard/business-profile" },
    { done: years >= 1, label: "Add at least one financial year", href: "/dashboard/financials" },
    { done: years >= 3, label: "Add three years of financials for trend charts", href: "/dashboard/financials" },
    // The automatic Verified badge reads exactly these three; other uploads do not count towards it.
    { done: ["registration", "tax", "cnic"].every((t) => latestByType.has(t)), label: "Upload your registration certificate, NTN certificate and CNIC", href: "/dashboard/verification" },
    { done: b.badge === "verified", label: "Earn the Verified badge", href: "/dashboard/verification" },
  ];

  // The one thing to do next: a rejected file first, then the first unfinished step.
  const nextStep = badDocs > 0 ? null : steps.find((s) => !s.done);

  return (
    <>
      {header(
        <span className="flex flex-wrap items-center gap-2">
          <span className="font-medium text-ink-2">{b.name}</span>
          <span aria-hidden>·</span>
          <span>{humanize(b.sector)}</span>
          <VerificationBadge badge={b.badge} />
        </span>,
        b,
      )}
      <div className="space-y-4">
        {badDocs > 0 && (
          <InlineAlert
            tone="warning"
            title={`${badDocs} ${badDocs === 1 ? "document needs" : "documents need"} to be re-uploaded.`}
            action={<Link href="/dashboard/verification" className={buttonClasses("secondary", "sm")}>Review</Link>}
          />
        )}
        {nextStep && !financials.isPending && !verification.isPending && (
          <InlineAlert
            tone="info"
            title={`Next: ${nextStep.label}`}
            action={<Link href={nextStep.href} className={buttonClasses("primary", "sm")}>Continue</Link>}
          />
        )}
        <KpiGrid cols={4}>
          <KpiTile label="Trust score" value={b.trust_score ?? null} suffix={b.trust_score != null ? "/ 100" : undefined} hint={b.trust_score == null ? "Upload verification documents" : undefined} href="/dashboard/verification" />
          <KpiTile
            label="Success probability"
            value={analytics.isPending ? "…" : a?.success_prob == null ? null : formatRatio(a.success_prob)}
            hint={analytics.isError && notFound(analytics.error) ? "Add financial records" : a?.risk ? `Risk: ${humanize(a.risk)}` : undefined}
            href="/dashboard/analytics"
          />
          <KpiTile label="Tier" value={b.tier ? <TierBadge tier={b.tier} /> : null} hint="Fundability tier" />
          <KpiTile label="Funding sought" value={b.funding_sought == null ? null : formatCompactCurrency(b.funding_sought)} href="/dashboard/business-profile" />
        </KpiGrid>
        <div className="grid gap-4 xl:grid-cols-12">
          <div className="min-w-0 xl:col-span-8">
            {years === 0 && !financials.isPending ? (
              <EmptyState
                title="No financial records yet"
                description="Add year-wise figures to see your revenue trend."
                action={<Link href="/dashboard/financials" className={buttonClasses("primary")}>Add financials</Link>}
              />
            ) : chart.isError && !notFound(chart.error) ? (
              <ErrorState title="Could not load the revenue chart" error={chart.error} onRetry={() => chart.refetch()} />
            ) : financials.isPending || chart.isPending ? (
              <Card><CardContent><LoadingBlock rows={4} label="Loading revenue chart" /></CardContent></Card>
            ) : (
              <ChartPanel
                title="Revenue by year (PKR)"
                series={chart.data ?? null}
                insufficientMessage="Add at least three years of financial records to draw the revenue trend."
                actions={<Link href="/dashboard/analytics" className={buttonClasses("ghost", "sm")}>View analytics</Link>}
              />
            )}
          </div>
          <Card className="xl:col-span-4" aria-labelledby="next-steps">
            <CardHeader titleId="next-steps" title="Next steps" />
            <CardContent className="pt-0">
              {financials.isPending || verification.isPending ? (
                <LoadingBlock rows={3} label="Loading next steps" />
              ) : (
                <ul className="space-y-1">
                  {steps.map((s) => (
                    <li key={s.label}>
                      <Link href={s.href} className="flex items-start gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-hover">
                        {s.done ? (
                          <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-success" strokeWidth={1.75} aria-hidden />
                        ) : (
                          <Circle className="mt-0.5 size-4 shrink-0 text-faint" strokeWidth={1.75} aria-hidden />
                        )}
                        <span className={s.done ? "text-muted line-through" : "text-ink"}>{s.label}</span>
                        <span className="sr-only">{s.done ? "(done)" : "(to do)"}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
        <div className="grid gap-4 xl:grid-cols-12">
          <Card className="xl:col-span-8" aria-labelledby="quick-links">
            <CardHeader titleId="quick-links" title="Tools" />
            <CardContent className="pt-0">
              <ul className="divide-y divide-border">
                {[
                  ["/dashboard/investors", "Discover investors", "Find investors whose preferences match your business."],
                  ["/dashboard/fundability-report", "Fundability report", "Download your diagnostic PDF."],
                  ["/dashboard/versions", "Version history", "See every saved change to your profile."],
                ].map(([href, t, d]) => (
                  <li key={href}>
                    <Link href={href} className="flex flex-col gap-0.5 rounded-md px-2 py-2.5 hover:bg-hover sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                      <span className="text-sm font-medium text-ink">{t}</span>
                      <span className="text-sm text-muted">{d}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
          <Card className="xl:col-span-4" aria-labelledby="recent-messages">
            <CardHeader titleId="recent-messages" title="Recent messages" actions={<Link href="/dashboard/messages" className={buttonClasses("ghost", "sm")}>View all</Link>} />
            <CardContent className="pt-0">
              {convs.isPending ? (
                <LoadingBlock rows={3} label="Loading messages" />
              ) : convs.isError ? (
                <ErrorState title="Could not load messages" error={convs.error} onRetry={() => convs.refetch()} />
              ) : convs.data.items.length === 0 ? (
                <p className="py-4 text-sm text-muted">No conversations yet. Investors can message you once matched.</p>
              ) : (
                <ul className="divide-y divide-border">
                  {[...convs.data.items]
                    .sort((x, y) => (y.last_message_at ?? y.created_at).localeCompare(x.last_message_at ?? x.created_at))
                    .slice(0, 3)
                    .map((c) => (
                      <li key={c.conv_id}>
                        <Link href={`/dashboard/messages/${c.conv_id}`} className="block rounded-md px-2 py-2.5 hover:bg-hover">
                          <span className="flex items-center justify-between gap-2">
                            <span className="truncate text-sm font-medium text-ink">{c.counterpart_name ?? "Conversation"}</span>
                            <span className="shrink-0 text-xs text-muted">{formatRelativeTime(c.last_message_at ?? c.created_at)}</span>
                          </span>
                          {c.last_message && <span className="mt-0.5 block truncate text-sm text-muted">{c.last_message}</span>}
                          {(c.unread_count ?? 0) > 0 && <span className="sr-only">{c.unread_count} unread</span>}
                        </Link>
                      </li>
                    ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </>
  );
}
