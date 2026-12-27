"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { Users } from "lucide-react";
import { toast } from "sonner";
import { investorApi, messagingApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { InvestorProfile } from "@/lib/api/types";
import { useAuth } from "@/providers/auth-provider";
import { SECTORS } from "@/lib/validation";
import { CompactSelect, DataTable, FiltersBar, PageHeader, Pagination, type AppliedFilter, type DataColumn } from "@/components/shared/misc";
import { EmptyState, LoadingBlock } from "@/components/shared/states";
import { Button, buttonClasses } from "@/components/ui/button";
import { formatCompactCurrency, humanize } from "@/lib/utils";

const SIZE = 20;

function ticket(i: InvestorProfile) {
  if (i.ticket_min == null && i.ticket_max == null) return "Not specified";
  return `${formatCompactCurrency(i.ticket_min)} – ${formatCompactCurrency(i.ticket_max)}`;
}

/** Investor directory (spec 4.5). Visibility rules (BR-7) are enforced by the backend. */
function DiscoverInvestors() {
  const { user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const sector = params.get("sector") ?? "";
  const q = params.get("q") ?? "";
  const page = Math.max(1, Number(params.get("page") ?? 1) || 1);
  const [search, setSearch] = useState(q);
  const [syncedQ, setSyncedQ] = useState(q);
  if (syncedQ !== q) {
    // URL changed externally (e.g. top-bar search): reflect it in the box.
    setSyncedQ(q);
    setSearch(q);
  }

  const setParams = (next: Record<string, string | number | null>) => {
    const sp = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(next)) {
      if (v === null || v === "" || (k === "page" && v === 1)) sp.delete(k);
      else sp.set(k, String(v));
    }
    const s = sp.toString();
    router.replace(s ? `${pathname}?${s}` : pathname, { scroll: false });
  };

  // Debounce free-text search into the URL.
  useEffect(() => {
    if (search === q) return;
    const t = setTimeout(() => setParams({ q: search.trim() || null, page: 1 }), 350);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  const query = useQuery({
    queryKey: ["investors", sector, q, page],
    queryFn: () => investorApi.list({ sector: sector || undefined, q: q || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const contact = useMutation({
    mutationFn: (userId: number) => messagingApi.open(userId),
    onSuccess: (r) => router.push(`/dashboard/messages/${r.conv_id}`),
    onError: (e) => toast.error(e instanceof ApiError && e.status === 403 ? "Messaging opens once you are matched with this investor." : errorMessage(e)),
  });

  const canMessage = user?.role === "business";
  const columns: DataColumn<InvestorProfile>[] = [
    {
      key: "name",
      header: "Name",
      mobile: "title",
      cell: (i) => (
        <div className="min-w-0">
          <Link href={`/dashboard/investors/${i.investor_id}`} className="font-medium text-ink hover:underline">{i.display_name}</Link>
          {i.organization && <p className="truncate text-xs text-muted">{i.organization}</p>}
        </div>
      ),
    },
    { key: "ticket", header: "Ticket size (PKR)", numeric: true, mobile: "field", mobileLabel: "Ticket size", cell: (i) => ticket(i) },
    { key: "sectors", header: "Sectors", mobile: "field", cell: (i) => i.sectors.join(", ") || "Not specified" },
    { key: "stages", header: "Stages", mobile: "field", cell: (i) => i.stages.map(humanize).join(", ") || "Not specified" },
  ];

  const applied: AppliedFilter[] = [];
  if (sector) applied.push({ key: "sector", label: "Sector", value: sector, onRemove: () => setParams({ sector: null, page: 1 }) });
  if (q) applied.push({ key: "q", label: "Search", value: q, onRemove: () => { setSearch(""); setParams({ q: null, page: 1 }); } });

  const d = query.data;
  // BR-7: the backend refuses the directory to businesses that are not verified. Say so, not "could not load".
  const restricted = user?.role === "business" && query.error instanceof ApiError && query.error.status === 403;
  if (restricted) {
    return (
      <>
        <PageHeader title="Discover investors" />
        <EmptyState
          icon={Users}
          title="Investors are visible to verified businesses"
          description="Your business needs the Verified badge before you can see investor profiles."
          action={<Link href="/dashboard/verification" className={buttonClasses("primary")}>Go to verification</Link>}
        />
      </>
    );
  }
  return (
    <>
      <PageHeader
        title={user?.role === "admin" ? "Investors" : "Discover investors"}
        description={user?.role === "admin" ? "All investor profiles." : "Investors whose visibility settings allow verified businesses to view them."}
      />
      <div className="space-y-3">
        <FiltersBar
          search={search}
          onSearchChange={setSearch}
          searchPlaceholder="Search investors"
          filters={
            <CompactSelect
              label="Sector"
              value={sector}
              onChange={(v) => setParams({ sector: v || null, page: 1 })}
              options={[{ value: "", label: "All sectors" }, ...SECTORS.map((s) => ({ value: s, label: s }))]}
            />
          }
          applied={applied}
          onClearAll={() => { setSearch(""); setParams({ sector: null, q: null, page: 1 }); }}
          resultCount={d?.total ?? null}
          resultNoun={d?.total === 1 ? "investor" : "investors"}
        />
        <DataTable
          caption="Investors"
          columns={columns}
          rows={d?.items}
          rowKey={(i) => i.investor_id}
          rowLabel={(i) => i.display_name}
          loading={query.isPending}
          error={query.isError ? query.error : undefined}
          onRetry={() => query.refetch()}
          empty={
            <EmptyState
              icon={Users}
              bordered={false}
              title={applied.length ? "No investors match these filters" : "No investors to show"}
              description={applied.length ? "Try removing a filter or changing the search." : "Only investors visible to your account appear here. Verified businesses see more investors."}
            />
          }
          rowActions={
            canMessage
              ? (i) =>
                  i.user_id ? (
                    <Button
                      variant="secondary"
                      size="sm"
                      aria-label={`Message ${i.display_name}`}
                      loading={contact.isPending && contact.variables === i.user_id}
                      onClick={() => contact.mutate(i.user_id!)}
                    >
                      Message
                    </Button>
                  ) : null
              : undefined
          }
          footer={d && d.total > 0 ? <Pagination inPanel page={d.page} size={d.size} total={d.total} onPage={(p) => setParams({ page: p })} /> : undefined}
        />
      </div>
    </>
  );
}

export default function DiscoverInvestorsPage() {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <DiscoverInvestors />
    </Suspense>
  );
}
