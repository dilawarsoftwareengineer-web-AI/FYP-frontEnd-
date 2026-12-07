"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { PageHeader } from "@/components/shared/misc";
import { AdminBusinessSearch } from "./admin-business-search";

function Search() {
  const q = useSearchParams().get("q") ?? "";
  // Re-mount when the top-bar query changes so the new keyword is applied.
  return <AdminBusinessSearch key={q} initialQuery={q} />;
}

export default function AdminBusinessesPage() {
  return (
    <>
      <PageHeader title="Businesses" meta="All business profiles. Open a business to view its details, analytics and reviews." />
      <Suspense fallback={null}>
        <Search />
      </Suspense>
    </>
  );
}
