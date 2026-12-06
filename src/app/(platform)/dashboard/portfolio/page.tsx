"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { investorApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { PageHeader, Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { formatCurrency, formatPercentage } from "@/lib/utils";

export default function PortfolioPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["portfolio"], queryFn: () => investorApi.portfolio() });
  const [company, setCompany] = useState("");
  const [amount, setAmount] = useState("");
  const [roi, setRoi] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const add = useMutation({
    mutationFn: () =>
      investorApi.addPortfolio({ company: company.trim(), amount: amount === "" ? null : Number(amount), roi: roi === "" ? null : Number(roi) }),
    onSuccess: () => {
      setCompany(""); setAmount(""); setRoi("");
      qc.invalidateQueries({ queryKey: ["portfolio"] });
      toast.success("Portfolio entry added.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const del = useMutation({
    mutationFn: (id: number) => investorApi.deletePortfolio(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["portfolio"] }),
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader title="Portfolio Showcase" description="Optional past investments shown on your investor profile (FR-3.3)." />
      <div className="space-y-6">
        <Card>
          <CardHeader title="Add an investment" />
          <CardContent>
            <form
              className="grid gap-3 sm:grid-cols-4 sm:items-end"
              noValidate
              onSubmit={(e) => {
                e.preventDefault();
                if (company.trim().length < 2) return setErr("Enter the company name.");
                if (amount !== "" && Number(amount) < 0) return setErr("Amount cannot be negative.");
                setErr(null);
                add.mutate();
              }}
            >
              <Input label="Company" value={company} onChange={(e) => setCompany(e.target.value)} required />
              <Input label="Amount (PKR)" type="number" value={amount} onChange={(e) => setAmount(e.target.value)} />
              <Input label="ROI (%)" type="number" step="any" value={roi} onChange={(e) => setRoi(e.target.value)} />
              <Button type="submit" loading={add.isPending}>Add entry</Button>
            </form>
            {err && <p role="alert" className="mt-2 text-sm text-danger">{err}</p>}
          </CardContent>
        </Card>
        <QueryState query={q} isEmpty={(d) => d.length === 0} empty={<EmptyState title="No portfolio entries" />}>
          {(rows) => (
            <Table head={["Company", "Amount", "ROI", ""]} caption="Portfolio">
              {rows.map((r) => (
                <tr key={r.entry_id} className="tabular">
                  <Td className="font-medium">{r.company}</Td>
                  <Td>{formatCurrency(r.amount)}</Td>
                  <Td>{formatPercentage(r.roi)}</Td>
                  <Td className="text-right">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-danger"
                      loading={del.isPending && del.variables === r.entry_id}
                      onClick={() => window.confirm(`Remove ${r.company} from your portfolio?`) && del.mutate(r.entry_id)}
                    >
                      Remove
                    </Button>
                  </Td>
                </tr>
              ))}
            </Table>
          )}
        </QueryState>
      </div>
    </>
  );
}
