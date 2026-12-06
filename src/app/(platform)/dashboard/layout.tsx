import { Suspense } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { LoadingBlock } from "@/components/shared/states";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="mx-auto w-full max-w-md p-8">
          <LoadingBlock rows={2} />
        </div>
      }
    >
      <AppShell>{children}</AppShell>
    </Suspense>
  );
}
