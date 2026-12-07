"use client";

import { Suspense } from "react";
import { PageHeader } from "@/components/shared/misc";
import { TableSkeleton } from "@/components/shared/states";
import { BusinessTable } from "./business-table";

export default function DiscoverPage() {
  return (
    <>
      <PageHeader title="Discover businesses" description="Search, filter and sort businesses on the platform. Filters are kept in the page address so you can share or bookmark a search." />
      <Suspense fallback={<TableSkeleton columns={6} label="Loading businesses" />}>
        <BusinessTable />
      </Suspense>
    </>
  );
}
