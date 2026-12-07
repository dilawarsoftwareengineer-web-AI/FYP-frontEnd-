"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Users } from "lucide-react";
import { adminApi, adminBatchApi, batchSummary } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { AdminUser } from "@/lib/api/types";
import { CompactSelect, DataTable, FiltersBar, PageHeader, Pagination, ReasonDialog, StatusBadge, type AppliedFilter, type DataColumn } from "@/components/shared/misc";
import { EmptyState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { formatDate, humanize } from "@/lib/utils";
import { DensityToggle, type Density } from "../_lib/admin-ui";

const ROLES = ["business", "investor", "admin"];

function UsersView() {
  const qc = useQueryClient();
  const params = useSearchParams();
  const [search, setSearch] = useState(params.get("q") ?? "");
  const [role, setRole] = useState("");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);
  const [density, setDensity] = useState<Density>("default");
  const [target, setTarget] = useState<AdminUser | null>(null);
  const [selected, setSelected] = useState<(string | number)[]>([]);
  const [batch, setBatch] = useState<"suspend" | "reactivate" | null>(null);
  const q = useQuery({
    queryKey: ["admin", "users", search, role, page, size],
    queryFn: () => adminApi.users({ q: search || undefined, role: role || undefined, page, size }),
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

  const batchUpdate = useMutation({
    mutationFn: ({ active, reason }: { active: boolean; reason: string }) => adminBatchApi.users(selected.map(Number), active, reason),
    onSuccess: (r) => {
      (r.failed.length ? toast.warning : toast.success)(batchSummary(r, "account"));
      setBatch(null);
      setSelected([]);
      qc.invalidateQueries({ queryKey: ["admin", "users"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const columns: DataColumn<AdminUser>[] = [
    { key: "email", header: "Email", mobile: "title", cell: (u) => <span className="font-medium text-ink">{u.email}</span> },
    { key: "role", header: "Role", cell: (u) => humanize(u.role) },
    { key: "status", header: "Status", mobile: "status", cell: (u) => <StatusBadge dot status={u.is_active ? "active" : "suspended"} /> },
    { key: "created", header: "Registered", numeric: true, cell: (u) => formatDate(u.created_at) },
    { key: "login", header: "Last sign-in", numeric: true, cell: (u) => (u.last_login_at ? formatDate(u.last_login_at) : "Never") },
  ];
  const applied: AppliedFilter[] = [
    ...(search ? [{ key: "q", label: "Email", value: search, onRemove: () => { setSearch(""); setPage(1); } }] : []),
    ...(role ? [{ key: "role", label: "Role", value: humanize(role), onRemove: () => { setRole(""); setPage(1); } }] : []),
  ];

  return (
    <>
      <PageHeader title="Users" meta="All registered accounts. Suspensions and reactivations are recorded in the audit log." />
      <DataTable
        caption="Registered users"
        columns={columns}
        rows={q.data?.items}
        rowKey={(u) => u.user_id}
        loading={q.isPending}
        error={q.isError ? q.error : undefined}
        onRetry={() => q.refetch()}
        density={density}
        selectable
        selected={selected}
        onSelectedChange={setSelected}
        rowLabel={(u) => u.email}
        batchActions={
          <>
            <Button size="sm" variant="danger" onClick={() => setBatch("suspend")}>Suspend selected</Button>
            <Button size="sm" variant="secondary" onClick={() => setBatch("reactivate")}>Reactivate selected</Button>
          </>
        }
        empty={<EmptyState bordered={false} icon={Users} title="No users found" description={applied.length ? "Try removing a filter." : undefined} />}
        toolbar={
          <FiltersBar
            search={search}
            onSearchChange={(v) => { setSearch(v); setPage(1); }}
            searchPlaceholder="Search by email"
            filters={
              <CompactSelect
                label="Role"
                value={role}
                onChange={(v) => { setRole(v); setPage(1); }}
                options={[{ value: "", label: "All roles" }, ...ROLES.map((r) => ({ value: r, label: humanize(r) }))]}
              />
            }
            end={<DensityToggle value={density} onChange={setDensity} />}
            applied={applied}
            onClearAll={() => { setSearch(""); setRole(""); setPage(1); }}
            resultCount={q.data?.total ?? null}
            resultNoun="users"
          />
        }
        rowActions={(u) =>
          u.role === "admin" ? null : (
            <Button variant={u.is_active ? "danger" : "secondary"} size="sm" onClick={() => setTarget(u)} aria-label={`${u.is_active ? "Suspend" : "Reactivate"} ${u.email}`}>
              {u.is_active ? "Suspend" : "Reactivate"}
            </Button>
          )
        }
        footer={q.data && q.data.total > 0 ? <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} onSizeChange={(s) => { setSize(s); setPage(1); }} /> : undefined}
      />
      <ReasonDialog
        open={!!target}
        title={target?.is_active ? `Suspend ${target?.email}` : `Reactivate ${target?.email ?? ""}`}
        confirmLabel={target?.is_active ? "Suspend account" : "Reactivate account"}
        destructive={target?.is_active}
        loading={toggle.isPending}
        onClose={() => setTarget(null)}
        onConfirm={(reason) => target && toggle.mutate({ u: target, reason })}
      />
      <ReasonDialog
        open={!!batch}
        title={batch ? `${batch === "suspend" ? "Suspend" : "Reactivate"} ${selected.length} account${selected.length === 1 ? "" : "s"}` : ""}
        description="Each account change is applied and audited separately with this reason. Your own account is skipped."
        confirmLabel={batch === "suspend" ? "Suspend selected" : "Reactivate selected"}
        destructive={batch === "suspend"}
        loading={batchUpdate.isPending}
        onClose={() => setBatch(null)}
        onConfirm={(reason) => batch && batchUpdate.mutate({ active: batch === "reactivate", reason })}
      />
    </>
  );
}

export default function AdminUsersPage() {
  return (
    <Suspense>
      <UsersView />
    </Suspense>
  );
}
