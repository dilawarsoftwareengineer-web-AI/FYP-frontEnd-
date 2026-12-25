"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { toast } from "sonner";
import { notificationApi, toPage } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { Notification } from "@/lib/api/types";
import { PageHeader, Pagination } from "@/components/shared/misc";
import { EmptyState, ErrorState, Skeleton } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Tabs, tabId, tabPanelId } from "@/components/ui/tabs";
import { cn, formatDate, formatRelativeTime } from "@/lib/utils";

const SIZE = 20;
type View = "all" | "unread";

function dayLabel(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "Earlier";
  const today = new Date();
  const start = (x: Date) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((start(today) - start(d)) / 86_400_000);
  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";
  return formatDate(d);
}

function groupByDay(items: Notification[]): [string, Notification[]][] {
  const map = new Map<string, Notification[]>();
  for (const n of items) {
    const k = dayLabel(n.created_at);
    map.set(k, [...(map.get(k) ?? []), n]);
  }
  return [...map.entries()];
}

export default function NotificationsPage() {
  const qc = useQueryClient();
  const [page, setPage] = useState(1);
  const [view, setView] = useState<View>("all");
  const q = useQuery({
    queryKey: ["notifications", view, page],
    queryFn: async () => toPage(await notificationApi.list(page, SIZE, view === "unread"), page, SIZE),
    placeholderData: keepPreviousData,
  });
  // Total unread across all pages (server-side), used for the tab count and Mark all.
  const unreadQ = useQuery({
    queryKey: ["notifications", "unread-count"],
    queryFn: async () => {
      const r = await notificationApi.unreadCount();
      return "unread" in r ? r.unread : r.count;
    },
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["notifications"] });
  const markOne = useMutation({ mutationFn: (id: number) => notificationApi.markRead(id), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) });
  const markUnread = useMutation({ mutationFn: (id: number) => notificationApi.markUnread(id), onSuccess: refresh, onError: (e) => toast.error(errorMessage(e)) });
  const markAll = useMutation({
    mutationFn: () => notificationApi.markAllRead(),
    onSuccess: () => {
      refresh();
      toast.success("All notifications marked as read.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const items = q.data?.items ?? [];
  const unreadTotal = unreadQ.data ?? items.filter((n) => !n.read).length;
  const shown = items;
  const changeView = (v: View) => {
    setView(v);
    setPage(1);
  };

  return (
    <>
      <PageHeader
        title="Notifications"
        description="Introductions, messages, verification results and review decisions."
        actions={
          <Button
            variant="secondary"
            icon={<CheckCheck className="size-4" aria-hidden />}
            onClick={() => markAll.mutate()}
            loading={markAll.isPending}
            disabled={unreadTotal === 0}
          >
            Mark all as read
          </Button>
        }
        tabs={
          <Tabs
            label="Filter notifications"
            idBase="notif"
            panels
            value={view}
            onChange={changeView}
            items={[
              { value: "all", label: "All" },
              { value: "unread", label: "Unread", count: unreadQ.data ?? null },
            ]}
          />
        }
      />
      <div role="tabpanel" id={tabPanelId("notif", view)} aria-labelledby={tabId("notif", view)} className="pt-6">
        {q.isPending ? (
          <div role="status" aria-label="Loading notifications" className="divide-y divide-border rounded-lg border border-border bg-surface">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="space-y-2 px-5 py-4">
                <Skeleton className="h-4 w-64" />
                <Skeleton className="h-3 w-40" />
              </div>
            ))}
          </div>
        ) : q.isError ? (
          <ErrorState title="Could not load notifications" error={q.error} onRetry={() => q.refetch()} />
        ) : shown.length === 0 ? (
          <EmptyState
            icon={Bell}
            title={view === "unread" ? "No unread notifications" : "No notifications"}
            description={view === "unread" ? "You are up to date." : "You will be notified about introductions, messages and verification results."}
            action={view === "unread" ? <Button variant="secondary" size="sm" onClick={() => changeView("all")}>Show all</Button> : undefined}
          />
        ) : (
          <div className="rounded-lg border border-border bg-surface" aria-busy={q.isFetching}>
            {groupByDay(shown).map(([day, list]) => (
              <section key={day} aria-label={day}>
                <h2 className="border-b border-border bg-subtle px-5 py-2 text-xs font-medium uppercase tracking-wide text-muted">{day}</h2>
                <ul className="divide-y divide-border border-b border-border last:border-b-0">
                  {list.map((n) => (
                    <li key={n.notification_id} className={cn("flex items-start gap-3 px-4 py-3 sm:px-5", !n.read && "bg-primary-subtle")}>
                      <span className={cn("mt-2 size-1.5 shrink-0 rounded-full", n.read ? "bg-transparent" : "bg-primary")} aria-hidden />
                      <div className="min-w-0 flex-1">
                        <p className={cn("text-sm text-ink", !n.read && "font-medium")}>
                          {!n.read && <span className="sr-only">Unread: </span>}
                          {n.link ? (
                            <Link href={n.link} className="hover:underline" onClick={() => !n.read && markOne.mutate(n.notification_id)}>
                              {n.title}
                            </Link>
                          ) : (
                            n.title
                          )}
                        </p>
                        {n.body && <p className="mt-0.5 text-sm text-muted">{n.body}</p>}
                        <p className="tabular mt-1 text-xs text-muted">
                          <time dateTime={n.created_at}>{formatRelativeTime(n.created_at)}</time>
                        </p>
                      </div>
                      {n.read ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="shrink-0"
                          aria-label={`Mark "${n.title}" as unread`}
                          onClick={() => markUnread.mutate(n.notification_id)}
                          loading={markUnread.isPending && markUnread.variables === n.notification_id}
                        >
                          Mark unread
                        </Button>
                      ) : (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="shrink-0"
                          aria-label={`Mark "${n.title}" as read`}
                          onClick={() => markOne.mutate(n.notification_id)}
                          loading={markOne.isPending && markOne.variables === n.notification_id}
                        >
                          Mark read
                        </Button>
                      )}
                    </li>
                  ))}
                </ul>
              </section>
            ))}
            <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={setPage} />
          </div>
        )}
      </div>
    </>
  );
}
