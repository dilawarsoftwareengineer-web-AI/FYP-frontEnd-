"use client";

import { useState } from "react";
import { toast } from "sonner";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { PageHeader } from "@/components/shared/misc";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { downloadBlob } from "@/lib/utils";

export default function FundabilityReportPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function download() {
    setLoading(true);
    setError(null);
    try {
      const blob = await businessApi.fundabilityReport();
      downloadBlob(blob, `fundability-report-${new Date().toISOString().slice(0, 10)}.pdf`);
      toast.success("Report downloaded.");
    } catch (e) {
      const msg =
        e instanceof ApiError && e.status === 409
          ? "Your profile is incomplete. Complete the business profile and add at least one financial record first."
          : errorMessage(e);
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeader title="Fundability Report" description="A PDF diagnostic generated from your profile, financial records, verification status and analytics (FR-9.6)." />
      <Card>
        <CardContent className="space-y-4">
          <div>
            <h2 className="font-semibold">What the report contains</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
              <li>Summary of your profile, Trust Score and tier</li>
              <li>Financial trends from your records</li>
              <li>Comparison with sector benchmarks where sufficient data exists</li>
              <li>Prioritised actions to improve fundability</li>
            </ul>
            <p className="mt-3 text-xs text-muted">The report is informational and is not financial advice.</p>
          </div>
          {error && <p role="alert" className="rounded-md bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>}
          <Button onClick={download} loading={loading}>Download report</Button>
        </CardContent>
      </Card>
    </>
  );
}
