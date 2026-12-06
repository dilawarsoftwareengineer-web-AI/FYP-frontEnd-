"use client";

import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { adminApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { AdminUser } from "@/lib/api/types";
import { PageHeader, Pagination, ReasonDialog, StatusBadge, Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatDate, humanize } from "@/lib/utils";

const SIZE = 20;

export default function AdminUsersPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [page, setPage] = useState(1);
  const [target, setTarget] = useState<AdminUser | null>(null);
  const q = useQuery({
    queryKey: ["admin", "users", search, role, page],
    queryFn: () => adminApi.users({ q: search || undefined, role: role || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const toggle = useMutation({
    mutationFn: ({ u, reason }: { u: AdminUser; reason: string }) => adminApi.setUserActive(u.user_id, !u.is_active, reason),
    onSuccess: (_d, { u }) => {
      toast.success(u.is_active ? "Account suspended." : "Account reactivated.");
      setTarget(null);
      qc.invalidateQueries({ queryKey: ["admin", "users"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader title="Users" description="All registered accounts. Suspensions are recorded in the audit log." />
      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <Input aria-label="Search by email" placeholder="Search by email" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        <Select aria-label="Role" placeholder="All roles" options={["business", "investor", "admin"].map((r) => ({ value: r, label: humanize(r) }))} value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }} />
      </div>
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No users found" />}>
        {(d) => (
          <>
            <Table head={["Email", "Role", "Status", "Registered", ""]} caption="Users">
              {d.items.map((u) => (
                <tr key={u.user_id}>
                  <Td className="font-medium">{u.email}</Td>
                  <Td>{humanize(u.role)}</Td>
                  <Td><StatusBadge status={u.is_active ? "active" : "suspended"} /></Td>
                  <Td>{formatDate(u.created_at)}</Td>
                  <Td className="text-right">
                    {u.role !== "admin" && (
                      <Button variant={u.is_active ? "danger" : "secondary"} size="sm" onClick={() => setTarget(u)}>
                        {u.is_active ? "Suspend" : "Reactivate"}
                      </Button>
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
        title={target?.is_active ? `Suspend ${target?.email}` : `Reactivate ${target?.email ?? ""}`}
        confirmLabel={target?.is_active ? "Suspend account" : "Reactivate account"}
        destructive={target?.is_active}
        loading={toggle.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && toggle.mutate({ u: target, reason })}
      />
    </>
  );
}
