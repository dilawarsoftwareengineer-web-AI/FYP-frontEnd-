"use client";

import Link from "next/link";
import { AlertTriangle, Inbox, Lock, WifiOff } from "lucide-react";
import { ApiError } from "@/lib/api/client";
import { Button, buttonClasses } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-md bg-border/70", className)} aria-hidden />;
}

export function LoadingBlock({ rows = 3, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div role="status" aria-live="polite" className="space-y-3">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} className="h-14 w-full" />
      ))}
    </div>
  );
}

export function EmptyState({ title, description, action }: { title: string; description?: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border bg-surface px-6 py-12 text-center">
      <Inbox className="mb-3 h-8 w-8 text-muted" aria-hidden />
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      {description && <p className="mt-1 max-w-md text-sm text-muted">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ForbiddenState({ message }: { message?: string }) {
  return (
    <div role="alert" className="flex flex-col items-center rounded-lg border border-border bg-surface px-6 py-12 text-center">
      <Lock className="mb-3 h-8 w-8 text-muted" aria-hidden />
      <h3 className="text-sm font-semibold">Access restricted</h3>
      <p className="mt-1 max-w-md text-sm text-muted">{message ?? "Your account does not have permission to view this page."}</p>
      <Link href="/dashboard" className={cn(buttonClasses("secondary", "sm"), "mt-4")}>
        Back to overview
      </Link>
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const e = error instanceof ApiError ? error : null;
  if (e?.kind === "forbidden") return <ForbiddenState message={e.message} />;
  if (e?.kind === "unauthorized") {
    return (
      <div role="alert" className="rounded-lg border border-border bg-surface px-6 py-10 text-center">
        <Lock className="mx-auto mb-3 h-8 w-8 text-muted" aria-hidden />
        <p className="text-sm">Your session has expired.</p>
        <Link href="/login" className={cn(buttonClasses("primary", "sm"), "mt-4")}>
          Log in
        </Link>
      </div>
    );
  }
  const network = e?.kind === "network";
  const Icon = network ? WifiOff : AlertTriangle;
  return (
    <div role="alert" className="flex flex-col items-center rounded-lg border border-danger/30 bg-surface px-6 py-10 text-center">
      <Icon className="mb-3 h-8 w-8 text-danger" aria-hidden />
      <h3 className="text-sm font-semibold">
        {network ? "Connection problem" : e?.kind === "not_found" ? "Not found" : "Could not load data"}
      </h3>
      <p className="mt-1 max-w-md text-sm text-muted">{error instanceof Error ? error.message : "Unexpected error."}</p>
      {e?.requestId && <p className="mt-1 text-xs text-muted">Reference: {e.requestId}</p>}
      {onRetry && e?.kind !== "not_found" && (
        <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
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
  children,
}: {
  query: QueryLike<T>;
  isEmpty?: (d: T) => boolean;
  empty?: React.ReactNode;
  loadingRows?: number;
  children: (data: T) => React.ReactNode;
}) {
  if (query.isPending) return <LoadingBlock rows={loadingRows} />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;
  const data = query.data as T;
  if (isEmpty && isEmpty(data)) return <>{empty ?? <EmptyState title="Nothing here yet" />}</>;
  return <>{children(data)}</>;
}
