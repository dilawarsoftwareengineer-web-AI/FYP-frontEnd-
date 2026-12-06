"use client";

import { PageHeader } from "@/components/shared/misc";
import { BusinessSearch } from "@/components/business/business-search";

export default function DiscoverPage() {
  return (
    <>
      <PageHeader title="Discover Businesses" description="Search, filter and sort businesses on the platform." />
      <BusinessSearch />
    </>
  );
}
