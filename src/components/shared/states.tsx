"use client";

import Link from "next/link";
import { Banner } from "@astryxdesign/core/Banner";
import { EmptyState as AstryxEmptyState } from "@astryxdesign/core/EmptyState";
import { AlertCircle, Inbox, Lock, WifiOff, type LucideIcon } from "lucide-react";
import { ApiError } from "@/lib/api/client";
import { Button, buttonClasses } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** DESIGN_SPEC 3.10 skeleton: bg skeleton, radius sm, 150ms delay, 1.2s pulse (static under reduced motion). */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton-pulse rounded-sm bg-skeleton", className)} aria-hidden />;
}

export function LoadingBlock({ rows = 3, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div role="status" aria-live="polite" className="space-y-3">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} className="h-14 w-full rounded-lg" />
      ))}
    </div>
  );
}

/** Skeleton rows that mirror a table (8 rows by default, spec 3.5). `widths` are Tailwind width classes per column. */
export function TableSkeleton({ rows = 8, columns = 4, label = "Loading" }: { rows?: number; columns?: number; label?: string }) {
  return (
    <div role="status" aria-live="polite">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className="flex h-10 items-center gap-6 border-b border-border px-5 last:border-b-0">
          {Array.from({ length: columns }).map((_, c) => (
            <Skeleton key={c} className={cn("h-3", c === 0 ? "w-40" : "w-20", c > 0 && "ml-auto")} />
          ))}
        </div>
      ))}
    </div>
  );
}

/** Skeleton for a row of KPI tiles. */
export function KpiSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div role="status" aria-live="polite" className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <span className="sr-only">Loading</span>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="min-h-26 rounded-lg border border-border bg-surface p-4">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="mt-3 h-6 w-20" />
          <Skeleton className="mt-3 h-3 w-28" />
        </div>
      ))}
    </div>
  );
}

/** Empty state: icon, title, one sentence, one action. `bordered` (default) wraps it in a panel. */
export function EmptyState({
  title,
  description,
  action,
  icon: Icon = Inbox,
  bordered = true,
  className,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
  icon?: LucideIcon;
  bordered?: boolean;
  className?: string;
}) {
  return (
    <div className={cn("flex justify-center px-6 py-12", bordered && "rounded-lg border border-border bg-surface", className)}>
      <AstryxEmptyState
        title={title}
        description={description}
        icon={<Icon className="size-5 text-muted" strokeWidth={1.75} />}
        actions={action}
      />
    </div>
  );
}

/** Inline alert. tone danger | warning | info | success. */
export function InlineAlert({
  tone = "danger",
  title,
  children,
  action,
  icon: Icon,
  className,
  role,
}: {
  tone?: "danger" | "warning" | "info" | "success";
  title?: React.ReactNode;
  children?: React.ReactNode;
  action?: React.ReactNode;
  icon?: LucideIcon;
  className?: string;
  role?: "alert" | "status";
}) {
  return (
    <Banner
      role={role ?? (tone === "danger" ? "alert" : "status")}
      className={className}
      status={tone === "danger" ? "error" : tone}
      title={title ?? children}
      description={title ? children : undefined}
      icon={Icon ? <Icon className="size-4" strokeWidth={1.75} aria-hidden /> : undefined}
      endContent={action}
    />
  );
}

export function ForbiddenState({ message }: { message?: string }) {
  return (
    <div role="alert" className="py-6">
      <Lock className="mb-3 size-5 text-faint" strokeWidth={1.75} aria-hidden />
      <h1 className="text-lg font-semibold text-ink">Access restricted</h1>
      <p className="mt-1 max-w-xl text-sm text-muted">{message ?? "Your account does not have permission to view this page."}</p>
      <Link href="/dashboard" className={cn(buttonClasses("secondary", "sm"), "mt-4")}>
        Back to Overview
      </Link>
    </div>
  );
}

/** Inline error alert with Retry (spec 3.10). `title` overrides the default heading, e.g. "Could not load recommendations". */
export function ErrorState({ error, onRetry, title }: { error: unknown; onRetry?: () => void; title?: string }) {
  const e = error instanceof ApiError ? error : null;
  if (e?.kind === "forbidden") return <ForbiddenState message={e.message} />;
  if (e?.kind === "unauthorized") {
    return (
      <InlineAlert
        tone="warning"
        icon={Lock}
        title="Your session has expired"
        action={<Link href="/login" className={buttonClasses("secondary", "sm")}>Log in</Link>}
      >
        Log in again to continue.
      </InlineAlert>
    );
  }
  const network = e?.kind === "network";
  return (
    <InlineAlert
      tone="danger"
      icon={network ? WifiOff : AlertCircle}
      title={title ?? (network ? "You appear to be offline" : e?.kind === "not_found" ? "Not found" : "Could not load data")}
      action={
        onRetry && e?.kind !== "not_found" ? (
          <Button variant="secondary" size="sm" onClick={onRetry}>
            Retry
          </Button>
        ) : undefined
      }
    >
      <p>{network ? "Changes will not be saved until the connection returns." : error instanceof Error ? error.message : "Unexpected error."}</p>
      {e?.requestId && <p className="mt-0.5 text-xs text-muted">Reference: {e.requestId}</p>}
    </InlineAlert>
  );
}

interface QueryLike<T> {
  data: T | undefined;
  isPending: boolean;
  isError: boolean;
  error: unknown;
  refetch: () => unknown;
}

/** Renders loading / error / empty / success for a TanStack query. */
export function QueryState<T>({
  query,
  isEmpty,
  empty,
  loadingRows,
  loading,
  errorTitle,
  children,
}: {
  query: QueryLike<T>;
  isEmpty?: (d: T) => boolean;
  empty?: React.ReactNode;
  loadingRows?: number;
  /** Custom skeleton matching the content shape. */
  loading?: React.ReactNode;
  errorTitle?: string;
  children: (data: T) => React.ReactNode;
}) {
  if (query.isPending) return <>{loading ?? <LoadingBlock rows={loadingRows} />}</>;
  if (query.isError) return <ErrorState error={query.error} title={errorTitle} onRetry={() => query.refetch()} />;
  const data = query.data as T;
  if (isEmpty && isEmpty(data)) return <>{empty ?? <EmptyState title="Nothing here yet" />}</>;
  return <>{children(data)}</>;
}
