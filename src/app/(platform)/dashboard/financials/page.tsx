"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { FinancialRecord } from "@/lib/api/types";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import { validateFinancial } from "@/lib/validation";
import { PageHeader, Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button, buttonClasses } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { SeriesChart } from "@/components/charts/chart";
import { formatCurrency, formatNumber, formatPercentage } from "@/lib/utils";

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

function RecordDialog({ initial, existing, onClose }: { initial: FinancialRecord; existing: boolean; onClose: () => void }) {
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
      description="Optional fields (expenses, cash balance) enable burn rate and runway."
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
        <Input label="Year" type="number" value={rec.year} disabled={existing} onChange={(e) => setRec({ ...rec, year: Number(e.target.value) })} error={errors.year} required />
        {FIELDS.map((f) => (
          <Input
            key={f.key}
            label={f.label}
            type="number"
            step="any"
            required={!f.optional}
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
  const qc = useQueryClient();
  const [editing, setEditing] = useState<{ rec: FinancialRecord; existing: boolean } | null>(null);
  const records = useQuery({
    queryKey: ["business", "financials"],
    queryFn: () => businessApi.financials(),
    enabled: !!biz.data,
  });
  const chart = useQuery({
    queryKey: ["chart", biz.data?.business_id, "revenue"],
    queryFn: () => businessApi.chart(biz.data!.business_id, "revenue"),
    enabled: !!biz.data && (records.data?.length ?? 0) > 0,
  });
  const del = useMutation({
    mutationFn: (year: number) => businessApi.deleteFinancial(year),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["business", "financials"] });
      toast.success("Record deleted.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (biz.data === null) {
    return (
      <>
        <PageHeader title="Financial Records" />
        <EmptyState title="Create your business profile first" action={<Link href="/dashboard/business-profile" className={buttonClasses("primary")}>Create profile</Link>} />
      </>
    );
  }
  const nextYear = () => {
    const years = (records.data ?? []).map((r) => r.year);
    const y = new Date().getFullYear();
    return years.includes(y) ? Math.min(...years) - 1 : y;
  };

  return (
    <>
      <PageHeader
        title="Financial Records"
        description="Year-wise figures used for charts, ranking and analytics. One record per year."
        actions={<Button onClick={() => setEditing({ rec: blank(nextYear()), existing: false })} disabled={!biz.data}>Add year</Button>}
      />
      <div className="space-y-6">
        <QueryState
          query={{ ...records, isPending: biz.isPending || records.isPending }}
          isEmpty={(d) => d.length === 0}
          empty={<EmptyState title="No financial records" description="Add at least one year to generate charts and analytics." />}
        >
          {(rows) => (
            <Table head={["Year", "Revenue", "Margin", "Growth", "Customers", "Prior funding", "Monthly exp.", "Cash", ""]} caption="Financial records">
              {[...rows].sort((a, b) => b.year - a.year).map((r) => (
                <tr key={r.year} className="tabular">
                  <Td className="font-medium">{r.year}</Td>
                  <Td>{formatCurrency(r.revenue)}</Td>
                  <Td>{formatPercentage(r.profit_margin)}</Td>
                  <Td>{formatPercentage(r.growth_rate)}</Td>
                  <Td>{formatNumber(r.customers)}</Td>
                  <Td>{formatCurrency(r.prior_funding)}</Td>
                  <Td>{formatCurrency(r.monthly_expenses)}</Td>
                  <Td>{formatCurrency(r.cash_balance)}</Td>
                  <Td className="whitespace-nowrap text-right">
                    <Button variant="ghost" size="sm" onClick={() => setEditing({ rec: r, existing: true })}>Edit</Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-danger"
                      loading={del.isPending && del.variables === r.year}
                      onClick={() => {
                        if (window.confirm(`Delete the ${r.year} record? This cannot be undone.`)) del.mutate(r.year);
                      }}
                    >
                      Delete
                    </Button>
                  </Td>
                </tr>
              ))}
            </Table>
          )}
        </QueryState>
        {(records.data?.length ?? 0) > 0 && (
          <Card>
            <CardHeader title="Revenue trend" />
            <CardContent>
              <QueryState query={chart}>{(s) => <SeriesChart series={s} title="Revenue by year" />}</QueryState>
            </CardContent>
          </Card>
        )}
      </div>
      {editing && <RecordDialog initial={editing.rec} existing={editing.existing} onClose={() => setEditing(null)} />}
    </>
  );
}
