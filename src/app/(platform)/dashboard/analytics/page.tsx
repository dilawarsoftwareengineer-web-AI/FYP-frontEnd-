"use client";

import Link from "next/link";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, ErrorState, LoadingBlock } from "@/components/shared/states";
import { AnalyticsPanel } from "@/components/business/analytics-panel";
import { buttonClasses } from "@/components/ui/button";

export default function AnalyticsPage() {
  const biz = useMyBusiness();
  return (
    <>
      <PageHeader
        title="Predictive Analytics"
        description="Success probability, risk, ROI, health score and runway computed from your financial records."
        actions={<Link href="/dashboard/fundability-report" className={buttonClasses("secondary")}>Fundability report</Link>}
      />
      {biz.isPending ? (
        <LoadingBlock />
      ) : biz.isError ? (
        <ErrorState error={biz.error} onRetry={() => biz.refetch()} />
      ) : !biz.data ? (
        <EmptyState title="No business profile" action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>} />
      ) : (
        <AnalyticsPanel businessId={biz.data.business_id} />
      )}
    </>
  );
}
