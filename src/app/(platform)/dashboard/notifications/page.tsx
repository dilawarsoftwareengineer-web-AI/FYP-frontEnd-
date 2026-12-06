"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { notificationApi, toPage } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { PageHeader, Pagination } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { cn, formatRelativeTime } from "@/lib/utils";

const SIZE = 20;

export default function NotificationsPage() {
  const qc = useQueryClient();
  const [page, setPage] = useState(1);
  const q = useQuery({
    queryKey: ["notifications", page],
    queryFn: async () => toPage(await notificationApi.list(page, SIZE), page, SIZE),
    placeholderData: keepPreviousData,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["notifications"] });
  const markOne = useMutation({ mutationFn: (id: number) => notificationApi.markRead(id), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) });
  const markAll = useMutation({
    mutationFn: () => notificationApi.markAllRead(),
    onSuccess: () => { refresh(); toast.success("All notifications marked as read."); },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader
        title="Notifications"
        actions={<Button variant="secondary" onClick={() => markAll.mutate()} loading={markAll.isPending} disabled={!q.data?.items.some((n) => !n.read)}>Mark all as read</Button>}
      />
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No notifications" />}>
        {(d) => (
          <>
            <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
              {d.items.map((n) => (
                <li key={n.notification_id} className={cn("flex items-start justify-between gap-3 px-4 py-3", !n.read && "bg-primary/5")}>
                  <div className="min-w-0">
                    <p className={cn("text-sm", !n.read && "font-semibold")}>
                      {n.link ? <Link href={n.link} className="hover:text-primary" onClick={() => !n.read && markOne.mutate(n.notification_id)}>{n.title}</Link> : n.title}
                    </p>
                    {n.body && <p className="text-sm text-muted">{n.body}</p>}
                    <p className="mt-0.5 text-xs text-muted">{formatRelativeTime(n.created_at)}</p>
                  </div>
                  {!n.read && (
                    <Button variant="ghost" size="sm" onClick={() => markOne.mutate(n.notification_id)} loading={markOne.isPending && markOne.variables === n.notification_id}>
                      Mark read
                    </Button>
                  )}
                </li>
              ))}
            </ul>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
    </>
  );
}
