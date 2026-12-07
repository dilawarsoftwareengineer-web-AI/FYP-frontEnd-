"use client";

import Link from "next/link";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, ErrorState, KpiSkeleton } from "@/components/shared/states";
import { buttonClasses } from "@/components/ui/button";
import { BusinessAnalytics } from "./business-analytics";

export default function AnalyticsPage() {
  const biz = useMyBusiness();
  return (
    <>
      <PageHeader
        title="Predictive analytics"
        description="Success probability, risk, ROI, health score and runway computed from your financial records."
        actions={
          <>
            <Link href="/dashboard/financials" className={buttonClasses("secondary")}>Update financials</Link>
            <Link href="/dashboard/fundability-report" className={buttonClasses("secondary")}>Fundability report</Link>
          </>
        }
      />
      {biz.isPending ? (
        <KpiSkeleton count={5} />
      ) : biz.isError ? (
        <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />
      ) : !biz.data ? (
        <EmptyState
          title="No business profile"
          description="Create your profile and add financial records to see analytics."
          action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>}
        />
      ) : (
        <BusinessAnalytics businessId={biz.data.business_id} />
      )}
    </>
  );
}
