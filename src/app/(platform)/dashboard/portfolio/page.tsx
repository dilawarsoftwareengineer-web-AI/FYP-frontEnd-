"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, Plus } from "lucide-react";
import { toast } from "sonner";
import { investorApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { PortfolioEntry } from "@/lib/api/types";
import { DataTable, KpiGrid, KpiTile, PageHeader, type DataColumn } from "@/components/shared/misc";
import { EmptyState, ErrorState, KpiSkeleton, TableSkeleton } from "@/components/shared/states";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { formatCurrency, formatPercentage, NOT_AVAILABLE } from "@/lib/utils";

function AddDialog({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const [company, setCompany] = useState("");
  const [amount, setAmount] = useState("");
  const [roi, setRoi] = useState("");
  const [errors, setErrors] = useState<{ company?: string; amount?: string }>({});
  const add = useMutation({
    mutationFn: () =>
      investorApi.addPortfolio({ company: company.trim(), amount: amount === "" ? null : Number(amount), roi: roi === "" ? null : Number(roi) }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      toast.success("Portfolio entry added.");
      onClose();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const submit = () => {
    const errs: typeof errors = {};
    if (company.trim().length < 2) errs.company = "Enter the company name.";
    if (amount !== "" && Number(amount) < 0) errs.amount = "Amount cannot be negative.";
    setErrors(errs);
    if (!Object.keys(errs).length) add.mutate();
  };
  return (
    <Dialog
      open
      onClose={onClose}
      size="form"
      title="Add company"
      description="Past investments appear on your investor profile."
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={add.isPending}>Cancel</Button>
          <Button type="submit" form="portfolio-add" loading={add.isPending} loadingLabel="Adding">Add company</Button>
        </>
      }
    >
      <form
        id="portfolio-add"
        noValidate
        className="grid gap-4 sm:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <fieldset disabled={add.isPending} className="contents">
          <Input wrapperClassName="sm:col-span-2" label="Company" required value={company} onChange={(e) => setCompany(e.target.value)} error={errors.company} />
          <Input label="Amount invested" optional prefix="PKR" numeric type="number" inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value)} error={errors.amount} />
          <Input label="Return on investment" optional suffix="%" numeric type="number" step="any" value={roi} onChange={(e) => setRoi(e.target.value)} />
        </fieldset>
      </form>
    </Dialog>
  );
}

function RemoveDialog({ entry, onClose }: { entry: PortfolioEntry; onClose: () => void }) {
  const qc = useQueryClient();
  const del = useMutation({
    mutationFn: () => investorApi.deletePortfolio(entry.entry_id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      toast.success(`${entry.company} removed from your portfolio.`);
      onClose();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <Dialog
      open
      onClose={onClose}
      title={`Remove ${entry.company}?`}
      footer={
        <>
          <Button variant="secondary" data-autofocus onClick={onClose}>Cancel</Button>
          <Button variant="destructive" loading={del.isPending} loadingLabel="Removing" onClick={() => del.mutate()}>Remove</Button>
        </>
      }
    >
      <p className="text-sm text-ink-2">The entry will no longer appear on your investor profile.</p>
    </Dialog>
  );
}

export default function PortfolioPage() {
  const q = useQuery({ queryKey: ["portfolio"], queryFn: () => investorApi.portfolio() });
  const [adding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<PortfolioEntry | null>(null);

  const rows = q.data;
  const amounts = rows?.map((r) => r.amount).filter((x): x is number => typeof x === "number") ?? [];
  const rois = rows?.map((r) => r.roi).filter((x): x is number => typeof x === "number") ?? [];
  const total = amounts.length ? amounts.reduce((a, b) => a + b, 0) : null;
  const avgRoi = rois.length ? rois.reduce((a, b) => a + b, 0) / rois.length : null;

  const columns: DataColumn<PortfolioEntry>[] = [
    { key: "company", header: "Company", mobile: "title", cell: (r) => <span className="font-medium text-ink">{r.company}</span> },
    { key: "sector", header: "Sector", cell: (r) => r.sector || NOT_AVAILABLE },
    { key: "year", header: "Year", numeric: true, cell: (r) => r.year ?? NOT_AVAILABLE },
    { key: "amount", header: "Amount (PKR)", numeric: true, mobileLabel: "Amount", cell: (r) => formatCurrency(r.amount) },
    { key: "roi", header: "ROI", numeric: true, cell: (r) => formatPercentage(r.roi) },
  ];

  return (
    <>
      <PageHeader
        title="Portfolio showcase"
        description="Optional past investments shown on your investor profile."
        actions={rows && rows.length > 0 ? <Button icon={<Plus className="size-4" aria-hidden />} onClick={() => setAdding(true)}>Add company</Button> : undefined}
      />
      <div className="space-y-6">
        {q.isPending ? (
          <>
            <KpiSkeleton count={3} />
            <TableSkeleton columns={5} rows={4} label="Loading portfolio" />
          </>
        ) : q.isError ? (
          <ErrorState title="Could not load your portfolio" error={q.error} onRetry={() => q.refetch()} />
        ) : rows!.length === 0 ? (
          <EmptyState
            icon={Briefcase}
            title="No portfolio entries"
            description="Add companies you have invested in to show your track record to businesses."
            action={<Button icon={<Plus className="size-4" aria-hidden />} onClick={() => setAdding(true)}>Add company</Button>}
          />
        ) : (
          <>
            <KpiGrid cols={3}>
              <KpiTile label="Companies" value={rows!.length} />
              <KpiTile label="Total invested" value={total === null ? null : formatCurrency(total)} hint={total === null ? "No amounts entered" : `Across ${amounts.length} entries with amounts`} />
              <KpiTile label="Average ROI" value={avgRoi === null ? null : formatPercentage(avgRoi)} hint={avgRoi === null ? "No ROI entered" : `Simple average of ${rois.length} entries`} />
            </KpiGrid>
            <DataTable
              columns={columns}
              rows={rows}
              rowKey={(r) => r.entry_id}
              caption="Portfolio entries"
              minWidth={560}
              rowActions={(r) => (
                <Button variant="ghost" size="sm" className="text-danger" onClick={() => setRemoving(r)} aria-label={`Remove ${r.company}`}>
                  Remove
                </Button>
              )}
            />
          </>
        )}
      </div>
      {adding && <AddDialog onClose={() => setAdding(false)} />}
      {removing && <RemoveDialog entry={removing} onClose={() => setRemoving(null)} />}
    </>
  );
}
