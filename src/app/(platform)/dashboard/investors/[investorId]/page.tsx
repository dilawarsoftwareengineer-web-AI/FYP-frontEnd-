"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, use } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { MessageSquare } from "lucide-react";
import { toast } from "sonner";
import { investorApi, messagingApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { PageHeader, Table, Td } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/states";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { formatCurrency, formatPercentage, humanize, NOT_AVAILABLE } from "@/lib/utils";

/** Investor profile as seen by a business (FR-3.1, FR-3.2). Visibility (BR-7) is enforced by the backend. */
function InvestorDetail({ params }: { params: Promise<{ investorId: string }> }) {
  const { investorId } = use(params);
  const { user } = useAuth();
  const router = useRouter();
  const q = useQuery({
    queryKey: ["investor", investorId],
    queryFn: () => investorApi.get(investorId),
    retry: (n, e) => !(e instanceof ApiError && (e.status === 403 || e.status === 404)) && n < 2,
  });
  const contact = useMutation({
    mutationFn: (userId: number) => messagingApi.open(userId),
    onSuccess: (r) => router.push(`/dashboard/messages/${r.conv_id}`),
    onError: (e) => toast.error(e instanceof ApiError && e.status === 403 ? "Messaging opens once you are matched with this investor." : errorMessage(e)),
  });

  if (q.isPending) return <LoadingBlock rows={4} label="Loading investor profile" />;
  if (q.isError) {
    const hidden = q.error instanceof ApiError && (q.error.status === 403 || q.error.status === 404);
    return hidden ? (
      <EmptyState
        title="This investor profile is not available"
        description="Investor profiles are visible to verified businesses, according to each investor's visibility setting."
        action={<Link href="/dashboard/investors" className={buttonClasses("secondary")}>Back to investors</Link>}
      />
    ) : (
      <ErrorState title="Could not load this investor" error={q.error} onRetry={() => q.refetch()} />
    );
  }

  const i = q.data;
  const userId = i.user_id;
  const facts: [string, string][] = [
    ["Sectors", i.sectors.join(", ") || NOT_AVAILABLE],
    ["Stages", i.stages.map(humanize).join(", ") || NOT_AVAILABLE],
    ["Ticket size", i.ticket_min == null && i.ticket_max == null ? NOT_AVAILABLE : `${formatCurrency(i.ticket_min)} to ${formatCurrency(i.ticket_max)}`],
  ];
  return (
    <>
      <PageHeader
        breadcrumbs={[{ label: "Investors", href: "/dashboard/investors" }, { label: i.display_name }]}
        title={i.display_name}
        meta={i.organization ?? undefined}
        actions={
          user?.role === "business" && userId ? (
            <Button icon={<MessageSquare className="size-4" aria-hidden />} loading={contact.isPending} loadingLabel="Opening" onClick={() => contact.mutate(userId)}>
              Message
            </Button>
          ) : undefined
        }
      />
      <div className="space-y-4">
        <Card aria-labelledby="inv-about">
          <CardHeader titleId="inv-about" title="Investment preferences" />
          <CardContent className="space-y-4 text-sm">
            {i.bio && <p className="whitespace-pre-line text-ink">{i.bio}</p>}
            <dl className="grid gap-4 sm:grid-cols-3">
              {facts.map(([label, value]) => (
                <div key={label}>
                  <dt className="text-muted">{label}</dt>
                  <dd className="mt-0.5 text-ink">{value}</dd>
                </div>
              ))}
            </dl>
          </CardContent>
        </Card>
        <section className="rounded-lg border border-border bg-surface" aria-labelledby="inv-portfolio">
          <h2 id="inv-portfolio" className="border-b border-border px-4 py-3 text-md font-semibold text-ink sm:px-5">Portfolio</h2>
          {i.portfolio?.length ? (
            <Table caption="Portfolio investments" minWidth={520} head={["Company", "Sector", { label: "Amount (PKR)", numeric: true }, { label: "ROI", numeric: true }, { label: "Year", numeric: true }]}>
              {i.portfolio.map((p) => (
                <tr key={p.entry_id} className="tabular">
                  <Td className="font-medium text-ink">{p.company}</Td>
                  <Td>{p.sector ?? NOT_AVAILABLE}</Td>
                  <Td numeric>{formatCurrency(p.amount)}</Td>
                  <Td numeric>{formatPercentage(p.roi)}</Td>
                  <Td numeric>{p.year ?? NOT_AVAILABLE}</Td>
                </tr>
              ))}
            </Table>
          ) : (
            <EmptyState bordered={false} title="No portfolio entries shared" />
          )}
        </section>
      </div>
    </>
  );
}

export default function InvestorDetailPage({ params }: { params: Promise<{ investorId: string }> }) {
  return (
    <Suspense fallback={<LoadingBlock rows={4} label="Loading investor profile" />}>
      <InvestorDetail params={params} />
    </Suspense>
  );
}
