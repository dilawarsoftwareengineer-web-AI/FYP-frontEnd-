"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { FinancialRecord } from "@/lib/api/types";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { SetupProgress } from "@/components/onboarding/setup-progress";
import { useBusinessSetup } from "@/components/onboarding/use-setup-steps";
import { validateFinancial } from "@/lib/validation";
import { KpiGrid, KpiTile, PageHeader, Table, Td } from "@/components/shared/misc";
import { FileSpreadsheet } from "lucide-react";
import { EmptyState, ErrorState, LoadingBlock, TableSkeleton } from "@/components/shared/states";
import { Button, buttonClasses } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { ChartPanel } from "@/components/charts/chart";
import { formatCompactCurrency, formatNumber, formatPercentage } from "@/lib/utils";

const FIELDS: { key: keyof FinancialRecord; label: string; optional?: boolean }[] = [
  { key: "revenue", label: "Revenue (PKR)" },
  { key: "profit_margin", label: "Profit margin (%)" },
  { key: "growth_rate", label: "Growth rate (%)" },
  { key: "future_valuation", label: "Expected valuation (PKR)", optional: true },
  { key: "customers", label: "Customers" },
  { key: "prior_funding", label: "Prior funding (PKR)" },
  { key: "monthly_expenses", label: "Monthly expenses (PKR)", optional: true },
  { key: "cash_balance", label: "Cash balance (PKR)", optional: true },
];

const blank = (year: number): FinancialRecord => ({
  year, revenue: null, profit_margin: null, growth_rate: null, future_valuation: null, customers: null,
  prior_funding: null, monthly_expenses: null, cash_balance: null,
});

/** FR-2.2: burn-rate inputs apply to startups only. */
const STARTUP_ONLY: (keyof FinancialRecord)[] = ["monthly_expenses", "cash_balance"];

function RecordDialog({ initial, existing, startup, onClose }: { initial: FinancialRecord; existing: boolean; startup: boolean; onClose: () => void }) {
  const qc = useQueryClient();
  const [rec, setRec] = useState<FinancialRecord>(initial);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useMutation({
    mutationFn: (r: FinancialRecord) => {
      const { year, record_id: _id, ...rest } = r;
      void _id;
      return businessApi.saveFinancial(year, rest);
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["business", "financials"] });
      qc.invalidateQueries({ queryKey: ["analytics"] });
      qc.invalidateQueries({ queryKey: ["chart"] });
      toast.success(`Financial record for ${rec.year} saved.`);
      onClose();
    },
    onError: (err) => {
      if (err instanceof ApiError && err.kind === "validation") setErrors(err.fieldErrors());
      toast.error(errorMessage(err));
    },
  });
  return (
    <Dialog
      open
      onClose={onClose}
      title={existing ? `Edit ${rec.year}` : "Add financial year"}
      size="form"
      description={startup ? "Optional fields (expected valuation, expenses, cash balance) enable valuation, burn rate and runway." : "Expected valuation is optional."}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button
            loading={save.isPending}
            onClick={() => {
              const errs = validateFinancial(rec);
              setErrors(errs);
              if (!Object.keys(errs).length) save.mutate(rec);
            }}
          >
            Save record
          </Button>
        </>
      }
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <Input label="Year" type="number" numeric value={rec.year} disabled={existing} onChange={(e) => setRec({ ...rec, year: Number(e.target.value) })} error={errors.year} required />
        {FIELDS.filter((f) => startup || !STARTUP_ONLY.includes(f.key)).map((f) => (
          <Input
            key={f.key}
            label={f.label}
            type="number"
            step="any"
            required={!f.optional}
            optional={f.optional}
            numeric
            value={rec[f.key] ?? ""}
            onChange={(e) => setRec({ ...rec, [f.key]: e.target.value === "" ? null : Number(e.target.value) })}
            error={errors[f.key]}
          />
        ))}
      </div>
    </Dialog>
  );
}

export default function FinancialsPage() {
  const biz = useMyBusiness();
  const setup = useBusinessSetup();
  const qc = useQueryClient();
  const [editing, setEditing] = useState<{ rec: FinancialRecord; existing: boolean } | null>(null);
  const [deleting, setDeleting] = useState<number | null>(null);
  const records = useQuery({
    queryKey: ["business", "financials"],
    queryFn: () => businessApi.financials(),
    enabled: !!biz.data,
  });
  const chart = useQuery({
    queryKey: ["chart", biz.data?.business_id, "revenue"],
    queryFn: () => businessApi.chart(biz.data!.business_id, "revenue"),
    enabled: !!biz.data && (records.data?.length ?? 0) > 0,
    retry: (n, e) => !(e instanceof ApiError && e.status === 404) && n < 2,
  });
  const del = useMutation({
    mutationFn: (year: number) => businessApi.deleteFinancial(year),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["business", "financials"] });
      qc.invalidateQueries({ queryKey: ["analytics"] });
      qc.invalidateQueries({ queryKey: ["chart"] });
      toast.success("Record deleted.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (biz.data === null) {
    return (
      <>
        <PageHeader title="Financial records" />
        <EmptyState title="Create your business profile first" action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>} />
      </>
    );
  }
  const nextYear = () => {
    const years = (records.data ?? []).map((r) => r.year);
    const y = new Date().getFullYear();
    return years.includes(y) ? Math.min(...years) - 1 : y;
  };

  const sorted = [...(records.data ?? [])].sort((a, b) => b.year - a.year);
  const latest = sorted[0];

  return (
    <>
      <PageHeader
        title="Financial records"
        description="Year-wise figures used for charts, ranking and analytics. One record per year."
        actions={<Button onClick={() => setEditing({ rec: blank(nextYear()), existing: false })} disabled={!biz.data}>Add year</Button>}
      />
      {setup && <SetupProgress steps={setup} current="financials" />}
      <div className="space-y-4">
        {biz.isError ? (
          <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />
        ) : biz.isPending || records.isPending ? (
          <TableSkeleton rows={4} columns={6} label="Loading financial records" />
        ) : records.isError ? (
          <ErrorState title="Could not load financial records" error={records.error} onRetry={() => records.refetch()} />
        ) : sorted.length === 0 ? (
          <EmptyState
            icon={FileSpreadsheet}
            title="No financial records"
            description="Add at least one year to generate charts and analytics."
            action={<Button onClick={() => setEditing({ rec: blank(nextYear()), existing: false })}>Add year</Button>}
          />
        ) : (
          <>
            <KpiGrid cols={4}>
              <KpiTile label={`Revenue ${latest.year}`} value={latest.revenue == null ? null : formatCompactCurrency(latest.revenue)} />
              <KpiTile label={`Profit margin ${latest.year}`} value={latest.profit_margin == null ? null : formatPercentage(latest.profit_margin)} />
              <KpiTile label={`Growth ${latest.year}`} value={latest.growth_rate == null ? null : formatPercentage(latest.growth_rate)} />
              <KpiTile label="Years recorded" value={sorted.length} hint={sorted.length < 3 ? "Charts need at least 3 years" : undefined} />
            </KpiGrid>
            <section className="rounded-lg border border-border bg-surface" aria-labelledby="fin-table">
              <div className="border-b border-border px-4 py-3 sm:px-5">
                <h2 id="fin-table" className="text-md font-semibold text-ink">Year-wise records</h2>
                <p className="text-xs text-muted">Amounts in PKR. Scroll horizontally on small screens.</p>
              </div>
              <Table
                caption="Financial records by year, amounts in PKR"
                minWidth={880}
                head={[
                  "Year",
                  { label: "Revenue (PKR)", numeric: true },
                  { label: "Margin (%)", numeric: true },
                  { label: "Growth (%)", numeric: true },
                  { label: "Customers", numeric: true },
                  { label: "Prior funding (PKR)", numeric: true },
                  { label: "Monthly expenses (PKR)", numeric: true },
                  { label: "Cash (PKR)", numeric: true },
                  "",
                ]}
              >
                {sorted.map((r) => (
                  <tr key={r.year} className="tabular">
                    <Td className="font-medium text-ink">{r.year}</Td>
                    <Td numeric>{formatNumber(r.revenue)}</Td>
                    <Td numeric>{formatPercentage(r.profit_margin)}</Td>
                    <Td numeric>{formatPercentage(r.growth_rate)}</Td>
                    <Td numeric>{formatNumber(r.customers)}</Td>
                    <Td numeric>{formatNumber(r.prior_funding)}</Td>
                    <Td numeric>{formatNumber(r.monthly_expenses)}</Td>
                    <Td numeric>{formatNumber(r.cash_balance)}</Td>
                    <Td className="whitespace-nowrap text-right">
                      <Button variant="ghost" size="sm" aria-label={`Edit ${r.year} record`} onClick={() => setEditing({ rec: r, existing: true })}>Edit</Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-danger"
                        aria-label={`Delete ${r.year} record`}
                        loading={del.isPending && del.variables === r.year}
                        onClick={() => setDeleting(r.year)}
                      >
                        Delete
                      </Button>
                    </Td>
                  </tr>
                ))}
              </Table>
            </section>
            {chart.isError && !(chart.error instanceof ApiError && chart.error.status === 404) ? (
              <ErrorState title="Could not load the revenue chart" error={chart.error} onRetry={() => chart.refetch()} />
            ) : chart.isPending ? (
              <LoadingBlock rows={3} label="Loading revenue chart" />
            ) : (
              <ChartPanel
                title="Revenue by year (PKR)"
                series={chart.data ?? null}
                insufficientMessage="Add at least three years of records to draw the revenue trend."
              />
            )}
          </>
        )}
      </div>
      {editing && <RecordDialog initial={editing.rec} existing={editing.existing} startup={biz.data?.business_type !== "established"} onClose={() => setEditing(null)} />}
      <Dialog
        open={deleting !== null}
        onClose={() => setDeleting(null)}
        title={`Delete the ${deleting ?? ""} record?`}
        description="This removes the year from your charts and analytics. This cannot be undone."
        footer={
          <>
            <Button variant="secondary" data-autofocus onClick={() => setDeleting(null)}>Cancel</Button>
            <Button
              variant="destructive"
              loading={del.isPending}
              onClick={() => {
                if (deleting !== null) del.mutate(deleting, { onSettled: () => setDeleting(null) });
              }}
            >
              Delete record
            </Button>
          </>
        }
      >
        {null}
      </Dialog>
    </>
  );
}
