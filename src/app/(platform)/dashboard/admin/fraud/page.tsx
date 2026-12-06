"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { adminApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { FraudAlert } from "@/lib/api/types";
import { PageHeader, Pagination, ReasonDialog, StatusBadge, Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize } from "@/lib/utils";

const SIZE = 20;

export default function FraudAlertsPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("open");
  const [page, setPage] = useState(1);
  const [target, setTarget] = useState<{ a: FraudAlert; next: "dismissed" | "confirmed" } | null>(null);
  const q = useQuery({
    queryKey: ["admin", "alerts", status, page],
    queryFn: () => adminApi.alerts({ status: status || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const update = useMutation({
    mutationFn: ({ a, next, reason }: { a: FraudAlert; next: "dismissed" | "confirmed"; reason: string }) => adminApi.updateAlert(a.alert_id, next, reason),
    onSuccess: () => {
      toast.success("Alert updated.");
      setTarget(null);
      qc.invalidateQueries({ queryKey: ["admin", "alerts"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader
        title="Fraud Alerts"
        description="Raised automatically when reported financial figures deviate strongly from sector statistics (FR-12.3)."
        actions={
          <div className="w-40">
            <Select aria-label="Status" placeholder="All" options={[{ value: "open", label: "Open" }, { value: "confirmed", label: "Confirmed" }, { value: "dismissed", label: "Dismissed" }]} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} />
          </div>
        }
      />
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No alerts" />}>
        {(d) => (
          <>
            <Table head={["Raised", "Type", "Severity", "Description", "Status", ""]} caption="Fraud alerts">
              {d.items.map((a) => (
                <tr key={a.alert_id}>
                  <Td className="whitespace-nowrap">{formatDateTime(a.created_at)}</Td>
                  <Td>{humanize(a.type)}</Td>
                  <Td><StatusBadge status={a.severity} /></Td>
                  <Td>
                    {a.description}
                    {a.business_id && <Link href={`/dashboard/businesses/${a.business_id}`} className="ml-1 text-primary hover:underline">View business</Link>}
                  </Td>
                  <Td><StatusBadge status={a.status} /></Td>
                  <Td className="whitespace-nowrap text-right">
                    {a.status === "open" && (
                      <>
                        <Button size="sm" variant="secondary" onClick={() => setTarget({ a, next: "confirmed" })}>Confirm fraud</Button>{" "}
                        <Button size="sm" variant="ghost" onClick={() => setTarget({ a, next: "dismissed" })}>Dismiss</Button>
                      </>
                    )}
                  </Td>
                </tr>
              ))}
            </Table>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
      <ReasonDialog
        open={!!target}
        title={target?.next === "confirmed" ? "Confirm alert as fraud" : "Dismiss alert"}
        confirmLabel={target?.next === "confirmed" ? "Confirm alert" : "Dismiss alert"}
        loading={update.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && update.mutate({ ...target, reason })}
      />
    </>
  );
}
