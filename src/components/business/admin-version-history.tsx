"use client";

import { useQuery } from "@tanstack/react-query";
import { adminExtraApi } from "@/lib/api/endpoints";
import { Table, Td } from "@/components/shared/misc";
import { EmptyState, QueryState, TableSkeleton } from "@/components/shared/states";
import { formatDateTime, humanize } from "@/lib/utils";

/** Read-only: an administrator can compare earlier values but cannot change or restore them. */
export function AdminVersionHistory({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["admin", "versions", businessId], queryFn: () => adminExtraApi.versions(businessId) });
  return (
    <QueryState
      query={q}
      loading={<TableSkeleton rows={3} columns={3} label="Loading version history" />}
      errorTitle="Could not load version history"
      isEmpty={(d) => d.items.length === 0}
      empty={<EmptyState title="No saved versions" description="This profile has not been changed since it was created." />}
    >
      {(d) => (
        <Table caption="Profile version history" head={["Version", "Saved", "Changed", "Values then"]}>
          {d.items.map((v) => (
            <tr key={v.id}>
              <Td>{v.version_number}</Td>
              <Td>{formatDateTime(v.saved_at)}</Td>
              <Td>{v.changed_fields.map(humanize).join(", ")}</Td>
              <Td>
                {Object.entries(v.snapshot ?? {}).filter(([, value]) => value != null && value !== "").map(([k, value]) => `${humanize(k)}: ${String(value)}`).join(" · ")}
              </Td>
            </tr>
          ))}
        </Table>
      )}
    </QueryState>
  );
}
