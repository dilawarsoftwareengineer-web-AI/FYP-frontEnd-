"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { toast } from "sonner";
import { investorApi, messagingApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { SECTORS } from "@/lib/validation";
import { PageHeader, Pagination } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatCompactCurrency, humanize } from "@/lib/utils";

const SIZE = 12;

/** Investor directory. Visibility rules (BR-7) are enforced by the backend. */
export default function DiscoverInvestorsPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [sector, setSector] = useState("");
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["investors", sector, page],
    queryFn: () => investorApi.list({ sector: sector || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const contact = useMutation({
    mutationFn: (userId: number) => messagingApi.open(userId),
    onSuccess: (r) => router.push(`/dashboard/messages/${r.conv_id}`),
    onError: (e) => toast.error(e instanceof ApiError && e.status === 403 ? "Messaging opens once you are matched with this investor." : errorMessage(e)),
  });
  return (
    <>
      <PageHeader
        title={user?.role === "admin" ? "Investors" : "Discover Investors"}
        description={user?.role === "admin" ? "All investor profiles." : "Investors whose visibility settings allow verified businesses to view them."}
        actions={
          <div className="w-56">
            <Select aria-label="Filter by sector" placeholder="All sectors" options={SECTORS.map((s) => ({ value: s, label: s }))} value={sector} onChange={(e) => { setSector(e.target.value); setPage(1); }} />
          </div>
        }
      />
      <QueryState
        query={q}
        isEmpty={(d) => d.items.length === 0}
        empty={<EmptyState title="No investors to show" description="Only investors visible to your account appear here. Verified businesses see more investors." />}
      >
        {(d) => (
          <>
            <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {d.items.map((i) => (
                <li key={i.investor_id}>
                  <Card className="h-full">
                    <CardContent className="flex h-full flex-col">
                      <p className="font-semibold">{i.display_name}</p>
                      <p className="tabular mt-1 text-sm text-muted">{formatCompactCurrency(i.ticket_min)} – {formatCompactCurrency(i.ticket_max)}</p>
                      <p className="mt-2 text-sm"><span className="text-muted">Sectors: </span>{i.sectors.join(", ") || "Not specified"}</p>
                      <p className="text-sm"><span className="text-muted">Stages: </span>{i.stages.map(humanize).join(", ") || "Not specified"}</p>
                      {i.bio && <p className="mt-2 line-clamp-3 text-sm text-muted">{i.bio}</p>}
                      {user?.role === "business" && i.user_id && (
                        <Button variant="secondary" size="sm" className="mt-auto self-start" loading={contact.isPending && contact.variables === i.user_id} onClick={() => contact.mutate(i.user_id!)}>
                          Send message
                        </Button>
                      )}
                    </CardContent>
                  </Card>
                </li>
              ))}
            </ul>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
    </>
  );
}
