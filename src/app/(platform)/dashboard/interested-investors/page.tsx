"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Users } from "lucide-react";
import { engagementApi, type InterestedInvestor } from "@/lib/api/endpoints";
import { DataTable, PageHeader, StatusBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { SegmentedControl } from "@/components/ui/tabs";
import { formatDateTime, humanize, NOT_AVAILABLE } from "@/lib/utils";

const THRESHOLDS = [
  { value: "0.6", label: "Match 60%+" },
  { value: "0.75", label: "75%+" },
  { value: "0.9", label: "90%+" },
];

function Signals({ s }: { s: InterestedInvestor["signals"] }) {
  const parts: React.ReactNode[] = [];
  if (s.introduction) parts.push(<StatusBadge key="i" status={s.introduction} label={`Introduction ${s.introduction}`} />);
  if (s.conversation_id) parts.push(<Link key="c" href={`/dashboard/messages/${s.conversation_id}`} className="text-sm text-primary hover:underline">Conversation</Link>);
  if (s.rating != null) parts.push(<span key="r" className="tabular text-sm text-ink-2">Rated {s.rating} / 5</span>);
  if (s.saved) parts.push(<span key="s" className="text-sm text-ink-2">Saved your profile</span>);
  if (s.recommendation_score != null) parts.push(<span key="m" className="tabular text-sm text-ink-2">Match {Math.round(s.recommendation_score * 100)}%</span>);
  return <div className="flex flex-wrap items-center gap-2">{parts}</div>;
}

export default function InterestedInvestorsPage() {
  const [threshold, setThreshold] = useState("0.6");
  const q = useQuery({
    queryKey: ["interested-investors", threshold],
    queryFn: () => engagementApi.interestedInvestors(Number(threshold)),
    placeholderData: keepPreviousData,
  });
  const columns: DataColumn<InterestedInvestor>[] = [
    {
      key: "name",
      header: "Investor",
      mobile: "title",
      cell: (i) => (
        <div>
          <Link href={`/dashboard/investors/${i.investor_id}`} className="font-medium text-ink hover:underline">{i.display_name}</Link>
          {i.organization && <div className="text-xs text-muted">{i.organization}</div>}
        </div>
      ),
    },
    { key: "sectors", header: "Sectors", cell: (i) => (i.sectors.length ? i.sectors.map(humanize).join(", ") : NOT_AVAILABLE) },
    { key: "signals", header: "Interest shown", cell: (i) => <Signals s={i.signals} /> },
    { key: "last", header: "Last activity", numeric: true, className: "whitespace-nowrap", cell: (i) => (i.last_activity_at ? formatDateTime(i.last_activity_at) : NOT_AVAILABLE) },
  ];
  return (
    <>
      <PageHeader
        title="Interested investors"
        description="Investors who requested an introduction, messaged you, rated or saved your profile, or whose recommendation match is above the selected threshold. Investors who have not contacted you are listed only once your business is Verified and if their profile is visible."
        actions={<SegmentedControl label="Minimum match score" value={threshold} onChange={setThreshold} items={THRESHOLDS} />}
      />
      <DataTable
        caption="Investors interested in your business"
        columns={columns}
        rows={q.data?.items}
        rowKey={(i) => i.investor_id}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        minWidth={720}
        empty={<EmptyState bordered={false} icon={Users} title="No interested investors yet" description="Investors appear here when they contact, rate or save your business, or when they are a strong recommendation match." />}
      />
    </>
  );
}
