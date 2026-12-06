"use client";

import { PageHeader } from "@/components/shared/misc";
import { BusinessSearch } from "@/components/business/business-search";

export default function AdminBusinessesPage() {
  return (
    <>
      <PageHeader title="Businesses" description="All business profiles. Open a business to view its details, analytics and reviews." />
      <BusinessSearch />
    </>
  );
}
