"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { recommendationApi, toPage } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { PageHeader, Pagination, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";
import { formatRatio, NOT_AVAILABLE } from "@/lib/utils";

const SIZE = 10;

export default function RecommendationsPage() {
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["recommendations", page, SIZE],
    queryFn: async () => toPage(await recommendationApi.list(page, SIZE), page, SIZE),
    placeholderData: keepPreviousData,
  });
  const noProfile = q.error instanceof ApiError && (q.error.status === 404 || q.error.status === 409);
  return (
    <>
      <PageHeader title="Recommendations" description="Businesses ranked by sector similarity, stage match and ticket-size compatibility with your preferences." />
      {noProfile ? (
        <EmptyState
          title="Set your investment preferences first"
          action={<Link href="/dashboard/investor-profile" className={buttonClasses("primary")}>Set preferences</Link>}
        />
      ) : (
        <QueryState
          query={q}
          isEmpty={(d) => d.items.length === 0}
          empty={<EmptyState title="No matching businesses yet" description="Recommendations include verified businesses only. Broaden your sectors or stages to see more." />}
        >
          {(d) => (
            <>
              <ol className="space-y-3">
                {d.items.map((r) => {
                  const reasons = Array.isArray(r.explanation) ? r.explanation : r.explanation ? [r.explanation] : [];
                  return (
                    <li key={r.business_id}>
                      <Card>
                        <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                          <div className="min-w-0">
                            <div className="flex flex-wrap items-center gap-2">
                              <Link href={`/dashboard/businesses/${r.business_id}`} className="font-semibold hover:text-primary">{r.name ?? `Business #${r.business_id}`}</Link>
                              <VerificationBadge badge={r.badge} />
                              <TierBadge tier={r.tier} />
                            </div>
                            {r.sector && <p className="text-sm text-muted">{r.sector}</p>}
                            <dl className="tabular mt-3 grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-4">
                              <div><dt className="text-xs text-muted">Sector similarity</dt><dd>{formatRatio(r.sector_sim)}</dd></div>
                              <div><dt className="text-xs text-muted">Stage match</dt><dd>{formatRatio(r.stage_match)}</dd></div>
                              <div><dt className="text-xs text-muted">Amount fit</dt><dd>{formatRatio(r.amount_compat)}</dd></div>
                              <div><dt className="text-xs text-muted">Trust Score</dt><dd>{r.trust_score ?? NOT_AVAILABLE}</dd></div>
                            </dl>
                            {reasons.length > 0 && (
                              <ul className="mt-3 list-disc space-y-0.5 pl-5 text-sm text-muted">
                                {reasons.map((x) => <li key={x}>{x}</li>)}
                              </ul>
                            )}
                          </div>
                          <div className="shrink-0 text-right">
                            <p className="tabular text-2xl font-semibold">{formatRatio(r.score)}</p>
                            <p className="text-xs text-muted">match score</p>
                            <Link href={`/dashboard/businesses/${r.business_id}`} className={buttonClasses("secondary", "sm", "mt-3")}>View business</Link>
                          </div>
                        </CardContent>
                      </Card>
                    </li>
                  );
                })}
              </ol>
              <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
            </>
          )}
        </QueryState>
      )}
    </>
  );
}
