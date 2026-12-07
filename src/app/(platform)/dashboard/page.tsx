"use client";

import { useAuth } from "@/providers/auth-provider";
import { PageHeader } from "@/components/shared/misc";
import { BusinessOverview } from "./_business/business-overview";
import { InvestorOverview } from "./_investor/investor-overview";

export default function OverviewPage() {
  const { user } = useAuth();
  return (
    <>
      {user?.role === "business" ? null : <PageHeader title="Overview" description="Your preferences and latest matches." />}
      {user?.role === "business" ? <BusinessOverview /> : user?.role === "investor" ? <InvestorOverview /> : null}
    </>
  );
}
