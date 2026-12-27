"use client";

import { useQuery } from "@tanstack/react-query";
import { reviewApi, type Labels } from "@/lib/api/verification";
import { ErrorState, LoadingBlock } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { formatDate } from "@/lib/utils";

/** The two dated statements. "Documents checked" and "confirmed on an official source" are never merged. */
export function VerificationLabels({ labels }: { labels: Labels }) {
  const { documents_checked: documents, official_source: official } = labels;
  return (
    <div className="space-y-3 text-sm">
      <dl className="space-y-3">
        <div>
          <dt className="font-medium text-ink">
            {documents.label}: {documents.met && documents.date ? formatDate(documents.date) : "not yet"}
          </dt>
          <dd className="text-muted">{documents.meaning}</dd>
        </div>
        <div>
          <dt className="font-medium text-ink">{official.label}</dt>
          <dd className="text-muted">
            {official.items.length ? (
              <ul>
                {official.items.map((i) => (
                  <li key={i.code} className="text-ink">
                    {i.name}: {formatDate(i.date)}
                  </li>
                ))}
              </ul>
            ) : (
              "No SECP or FBR confirmation is recorded for the live result."
            )}
          </dd>
        </div>
      </dl>
      <p className="text-xs text-muted">Authenticity detector unavailable: whether a document is genuine needs manual evidence review.</p>
      <p className="text-xs text-muted">{labels.disclaimer}</p>
    </div>
  );
}

/** For investors and other viewers of a profile: names and dates only. */
export function VerificationSummaryCard({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["verification-summary", businessId], queryFn: () => reviewApi.summary(businessId), retry: 1 });
  if (q.isPending) return <LoadingBlock rows={3} label="Loading verification" />;
  if (q.isError) return <ErrorState title="Could not load the verification summary" error={q.error} onRetry={() => q.refetch()} />;
  return (
    <Card aria-labelledby="verification-summary">
      <CardHeader titleId="verification-summary" title="What was verified" />
      <CardContent>
        <VerificationLabels labels={q.data} />
      </CardContent>
    </Card>
  );
}
