"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowDownRight, ArrowUpRight, ChevronDown, ChevronRight, ChevronUp, ChevronsUpDown, Info, Search, X } from "lucide-react";
import { Table as AstryxTable, TableBody, TableCell, TableHeader, TableHeaderCell, TableRow } from "@astryxdesign/core/Table";
import { Badge, type BadgeTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { Breadcrumbs, type Crumb } from "@/components/layout/breadcrumbs";
import { EmptyState, ErrorState, TableSkeleton } from "@/components/shared/states";
import { cn, humanize, NOT_AVAILABLE } from "@/lib/utils";

/* ------------------------------------------------------------------ Page header (3.16) */

export function PageHeader({
  title,
  description,
  meta,
  actions,
  breadcrumbs,
  badge,
  tabs,
  className,
}: {
  title: React.ReactNode;
  /** One-line text-sm muted line under the title (alias of `meta`). */
  description?: React.ReactNode;
  meta?: React.ReactNode;
  /** Right-aligned actions; max one primary. Wraps under the title on mobile. */
  actions?: React.ReactNode;
  /** Rendered only at depth >= 2. */
  breadcrumbs?: Crumb[];
  /** Single status badge next to the title. */
  badge?: React.ReactNode;
  /** Tabs row (e.g. <Tabs/>) rendered under the header. */
  tabs?: React.ReactNode;
  className?: string;
}) {
  const sub = meta ?? description;
  return (
    <header className={cn("pb-5", tabs && "pb-0", className)}>
      {breadcrumbs && breadcrumbs.length >= 2 && <Breadcrumbs items={breadcrumbs} className="mb-2" />}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold text-ink sm:text-[1.75rem] sm:leading-9">{title}</h1>
            {badge}
          </div>
          {sub && <p className="mt-1 max-w-3xl text-sm text-muted">{sub}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2 sm:shrink-0 sm:justify-end">{actions}</div>}
      </div>
      {tabs && <div className="mt-4">{tabs}</div>}
    </header>
  );
}

/* ------------------------------------------------------------------ Badges (3.7) */

const BADGE_TONE: Record<string, BadgeTone> = {
  verified: "success",
  partially_verified: "warning",
  pending: "warning",
  in_review: "warning",
  unverified: "neutral",
  not_verified: "neutral",
  rejected: "danger",
  flagged: "danger",
};

export function VerificationBadge({ badge, dot }: { badge: string | null | undefined; dot?: boolean }) {
  if (!badge) return <Badge dot={dot}>Unverified</Badge>;
  return <Badge dot={dot} tone={BADGE_TONE[badge] ?? "neutral"}>{humanize(badge)}</Badge>;
}

/** FR-11.3: average investor rating, shown on every business card. */
export function RatingLabel({ value }: { value: number | null | undefined }) {
  if (!value) return <span className="text-xs text-muted">No ratings</span>;
  return <span className="tabular whitespace-nowrap">{value.toFixed(1)} / 5</span>;
}

/** Muted gold, blue and emerald. The label always carries the meaning, so colour is never the only cue. */
const TIER_STYLE: Record<string, string> = {
  tier_1: "bg-tier-gold-bg text-tier-gold",
  tier_2: "bg-info-bg text-info",
  tier_3: "bg-primary-subtle text-primary",
};

export function TierBadge({ tier }: { tier: string | null | undefined }) {
  if (!tier) return <span className="text-xs text-muted">Awaiting classification</span>;
  return (
    <span className={cn("inline-flex items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold", TIER_STYLE[tier] ?? "bg-subtle text-ink-2")}>
      {humanize(tier)}
    </span>
  );
}

const STATUS_TONE: Record<string, BadgeTone> = {
  passed: "success",
  approved: "success",
  resolved: "success",
  active: "success",
  accepted: "success",
  processed: "success",
  verified: "success",
  operational: "success",
  processing: "warning",
  uploaded: "warning",
  pending: "warning",
  in_review: "warning",
  open: "warning",
  needs_review: "warning",
  under_review: "warning",
  resubmission_required: "danger",
  degraded: "warning",
  failed: "danger",
  rejected: "danger",
  unreadable: "danger",
  suspended: "danger",
  confirmed: "danger",
  removed: "danger",
  flagged: "danger",
  down: "danger",
  dismissed: "neutral",
  declined: "neutral",
  draft: "neutral",
  not_submitted: "neutral",
  critical: "danger",
  high: "danger",
  medium: "warning",
  low: "neutral",
};

export function statusTone(status: string | null | undefined): BadgeTone {
  return (status && STATUS_TONE[status]) || "neutral";
}

export function StatusBadge({ status, dot, label }: { status: string | null | undefined; dot?: boolean; label?: string }) {
  if (!status) return <Badge dot={dot}>{NOT_AVAILABLE}</Badge>;
  return <Badge dot={dot} tone={statusTone(status)}>{label ?? humanize(status)}</Badge>;
}

/* ------------------------------------------------------------------ KPI tile (3.4) */

export interface KpiTileProps {
  label: string;
  /** Pre-formatted value. null/undefined/"Not available" renders the unknown state. */
  value: React.ReactNode;
  /** Suffix in muted text, e.g. "/ 100". */
  suffix?: React.ReactNode;
  /** Delta text, e.g. "+6 since last review". */
  delta?: React.ReactNode;
  /** Direction for colour + arrow; "neutral" renders muted with no arrow. */
  trend?: "up" | "down" | "neutral";
  /** When true, "down" is good (e.g. expenses): colours flip, arrow stays truthful. */
  invertTrend?: boolean;
  /** Period text, e.g. "Jun 2026" or "Last 30 days". */
  period?: React.ReactNode;
  /** Context line (alias kept from `Stat.hint`); for unknown values explain why ("Add FY2024 financials"). */
  hint?: React.ReactNode;
  /** Tooltip text explaining the formula; renders an (i) button. */
  info?: string;
  /** Queue tiles are links (spec 3.4). */
  href?: string;
  className?: string;
}

/** NFR-U2: every score, tier and probability gets a plain-language explanation. */
export const SCORE_INFO: Record<string, string> = {
  "Trust score": "0 to 100: how well uploaded documents match the profile and pass validity checks. It does not predict success.",
  Tier: "Verified businesses only. Tier 1 is strongest, from revenue, growth, age, trust score and reviews.",
  "Success probability": "Model estimate of the probability of raising funding, from your financial records.",
  "Risk category": "Low, Moderate or High, based on the success probability.",
  "Expected ROI": "Typical (median) return reported for this sector. It is not a promise.",
  "Health score": "0 to 100: revenue and customer growth, financial stability and previous funding.",
  Runway: "Months the current cash balance covers monthly expenses.",
};

export function KpiTile({ label, value, suffix, delta, trend, invertTrend, period, hint, info, href, className }: KpiTileProps) {
  const unknown = value === null || value === undefined || value === "" || value === NOT_AVAILABLE;
  const good = trend === "neutral" || !trend ? null : (trend === "up") !== !!invertTrend;
  const Arrow = trend === "up" ? ArrowUpRight : trend === "down" ? ArrowDownRight : null;
  const explanation = info ?? SCORE_INFO[label];
  // A linked tile cannot contain the (i) button (a control inside a link), so it shows the text instead.
  const tooltip = href ? undefined : explanation;
  const context = hint ?? (href ? explanation : undefined);
  const body = (
    <>
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm text-muted">{label}</p>
        {tooltip && (
          <span className="group/info relative">
            <button type="button" aria-label={`About ${label}`} className="-m-1 rounded-sm p-1 text-faint hover:text-muted">
              <Info className="size-3.5" strokeWidth={1.75} aria-hidden />
            </button>
            <span
              role="tooltip"
              className="pointer-events-none absolute right-0 top-6 z-20 hidden w-60 rounded-md bg-ink px-2.5 py-2 text-xs text-surface shadow-md group-focus-within/info:block group-hover/info:block"
            >
              {tooltip}
            </span>
          </span>
        )}
      </div>
      {unknown ? (
        <p className="mt-1.5 text-base text-muted">{NOT_AVAILABLE}</p>
      ) : (
        <p className="tabular mt-1.5 font-display text-lg font-bold wrap-anywhere text-ink sm:text-xl">
          {value}
          {suffix && <span className="ml-1 text-base font-normal text-muted">{suffix}</span>}
        </p>
      )}
      {(delta || period) && (
        <p className="mt-1 flex flex-wrap items-center gap-x-2 text-sm">
          {delta && (
            <span className={cn("tabular inline-flex items-center gap-0.5", good === null ? "text-muted" : good ? "text-success" : "text-danger")}>
              {Arrow && <Arrow className="size-3.5" strokeWidth={1.75} aria-hidden />}
              {delta}
            </span>
          )}
          {period && <span className="text-xs text-muted">{period}</span>}
        </p>
      )}
      {context && <p className="mt-1 text-xs text-muted">{context}</p>}
    </>
  );
  const cls = cn("block min-h-26 min-w-0 rounded-lg border border-border bg-surface p-4 shadow-sm sm:p-5", className);
  if (href) {
    return (
      <Link href={href} className={cn(cls, "transition-[box-shadow,translate,border-color] duration-(--duration-base) hover:-translate-y-0.5 hover:border-primary-border hover:shadow-md")}>
        {body}
      </Link>
    );
  }
  return <div className={cls}>{body}</div>;
}

/** Row of KPI tiles: 2 per row on mobile, 4 (or 3) at >=1024. */
export function KpiGrid({ children, cols = 4, className }: { children: React.ReactNode; cols?: 3 | 4; className?: string }) {
  return <div className={cn("grid grid-cols-2 gap-4", cols === 4 ? "lg:grid-cols-4" : "lg:grid-cols-3", className)}>{children}</div>;
}

/** Backward-compatible alias of KpiTile. */
export function Stat({ label, value, hint, href }: { label: string; value: React.ReactNode; hint?: React.ReactNode; href?: string }) {
  return <KpiTile label={label} value={value} hint={hint} href={href} />;
}

/* ------------------------------------------------------------------ Pagination (3.12) */

function pageList(page: number, pages: number): (number | "...")[] {
  if (pages <= 7) return Array.from({ length: pages }, (_, i) => i + 1);
  const out: (number | "...")[] = [1];
  const start = Math.max(2, Math.min(page - 1, pages - 4));
  const end = Math.min(pages - 1, Math.max(page + 1, 5));
  if (start > 2) out.push("...");
  for (let p = start; p <= end; p++) out.push(p);
  if (end < pages - 1) out.push("...");
  out.push(pages);
  return out;
}

export function Pagination({
  page,
  size,
  total,
  onPage,
  onSizeChange,
  sizes = [10, 20, 50],
  inPanel,
  className,
}: {
  page: number;
  size: number;
  total: number;
  onPage: (p: number) => void;
  /** Shows a rows-per-page select when provided. */
  onSizeChange?: (s: number) => void;
  sizes?: number[];
  /** Render as a panel footer (border-t, h-12). */
  inPanel?: boolean;
  className?: string;
}) {
  const pages = Math.max(1, Math.ceil(total / size));
  if (total <= size && !onSizeChange) return null;
  const from = total === 0 ? 0 : (page - 1) * size + 1;
  const to = Math.min(total, page * size);
  return (
    <nav
      aria-label="Pagination"
      className={cn(
        "flex items-center justify-between gap-3 text-sm text-muted",
        inPanel ? "min-h-12 border-t border-border px-4 py-2" : "mt-4",
        className,
      )}
    >
      <span className="tabular hidden sm:inline">
        Showing {from.toLocaleString("en-PK")}-{to.toLocaleString("en-PK")} of {total.toLocaleString("en-PK")}
      </span>
      <div className="flex w-full items-center justify-between gap-2 sm:w-auto sm:justify-end">
        {onSizeChange && (
          <label className="hidden items-center gap-2 lg:flex">
            Rows
            <select
              value={size}
              onChange={(e) => onSizeChange(Number(e.target.value))}
              className="h-8 rounded-md border border-border-strong bg-surface px-2 text-sm text-ink"
            >
              {sizes.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </label>
        )}
        <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          Previous
        </Button>
        <span className="tabular sm:hidden">Page {page} of {pages}</span>
        <ul className="hidden items-center gap-1 sm:flex">
          {pageList(page, pages).map((p, i) =>
            p === "..." ? (
              <li key={`e${i}`} className="px-1 text-faint" aria-hidden>...</li>
            ) : (
              <li key={p}>
                <button
                  type="button"
                  onClick={() => onPage(p)}
                  aria-current={p === page ? "page" : undefined}
                  aria-label={`Page ${p}`}
                  className={cn(
                    "tabular inline-flex h-8 min-w-8 items-center justify-center rounded-md px-2 text-sm",
                    p === page ? "bg-primary-subtle font-medium text-primary" : "text-ink-2 hover:bg-hover",
                  )}
                >
                  {p}
                </button>
              </li>
            ),
          )}
        </ul>
        <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Next
        </Button>
      </div>
    </nav>
  );
}

/* ------------------------------------------------------------------ Reason dialog */

/** Confirmation dialog that requires a written reason (BR-12: admin actions are audited with reasons). */
export function ReasonDialog({
  open,
  title,
  description,
  confirmLabel,
  destructive,
  loading,
  onClose,
  onConfirm,
}: {
  open: boolean;
  title: string;
  description?: string;
  confirmLabel: string;
  destructive?: boolean;
  loading?: boolean;
  onClose: () => void;
  onConfirm: (reason: string) => void;
}) {
  const [reason, setReason] = useState("");
  const [touched, setTouched] = useState(false);
  const invalid = reason.trim().length < 5;
  const close = () => {
    setReason("");
    setTouched(false);
    onClose();
  };
  return (
    <Dialog
      open={open}
      onClose={close}
      title={title}
      description={description}
      footer={
        <>
          <Button variant="secondary" onClick={close}>
            Cancel
          </Button>
          <Button
            variant={destructive ? "destructive" : "primary"}
            loading={loading}
            onClick={() => {
              setTouched(true);
              if (!invalid) onConfirm(reason.trim());
            }}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <Textarea
        label="Reason (recorded in the audit log)"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        error={touched && invalid ? "Enter a reason of at least 5 characters." : undefined}
      />
    </Dialog>
  );
}

/* ------------------------------------------------------------------ Simple table (3.5) */

export type HeadCell = string | { label: string; numeric?: boolean; srOnly?: boolean; className?: string };

/**
 * Simple dense table (spec 3.5): subtle header h-9, 40px rows, row hover, no zebra. Scrolls horizontally on narrow viewports.
 * Head entries may be strings or `{ label, numeric }` to right-align. Empty-string heads render an sr-only "Actions".
 */
export function Table({
  head,
  children,
  caption,
  bordered = true,
  minWidth = 560,
  className,
}: {
  head: HeadCell[];
  children: React.ReactNode;
  caption?: string;
  /** Wrap in its own panel border (default). Set false inside a Panel. */
  bordered?: boolean;
  minWidth?: number;
  className?: string;
}) {
  return (
    <div className={cn("relative overflow-x-auto", bordered && "rounded-lg border border-border bg-surface", className)}>
      <AstryxTable className="w-full text-left text-sm" style={{ minWidth }}>
        {caption && <caption className="sr-only">{caption}</caption>}
        <TableHeader className="border-b border-border bg-subtle">
          <TableRow>
            {head.map((h, i) => {
              const c = typeof h === "string" ? { label: h } : h;
              return (
                <TableHeaderCell
                  key={`${c.label}-${i}`}
                  scope="col"
                  className={cn(
                    "h-9 px-3 font-medium whitespace-nowrap text-muted first:pl-5 last:pr-5",
                    c.numeric && "text-right",
                    c.className,
                  )}
                >
                  {!c.label ? <span className="sr-only">Actions</span> : c.srOnly ? <span className="sr-only">{c.label}</span> : c.label}
                </TableHeaderCell>
              );
            })}
          </TableRow>
        </TableHeader>
        <TableBody className="[&>tr]:border-b [&>tr]:border-border [&>tr:last-child]:border-b-0 [&>tr]:transition-colors [&>tr:hover]:bg-hover">
          {children}
        </TableBody>
      </AstryxTable>
    </div>
  );
}

export function Td({ children, className, numeric, colSpan }: { children?: React.ReactNode; className?: string; numeric?: boolean; colSpan?: number }) {
  return (
    <TableCell colSpan={colSpan} className={cn("h-10 px-3 py-2 align-middle text-ink first:pl-5 last:pr-5", numeric && "num tabular", className)}>
      {children}
    </TableCell>
  );
}

/* ------------------------------------------------------------------ DataTable (3.5) */

export interface DataColumn<T> {
  key: string;
  header: React.ReactNode;
  cell: (row: T) => React.ReactNode;
  /** Right-align + tabular (numbers, currency, percent, dates). */
  numeric?: boolean;
  sortable?: boolean;
  className?: string;
  headerClassName?: string;
  /**
   * Mobile card role (<768): "title" (line 1 left), "status" (line 1 right), "field" (label/value grid, first 3 shown),
   * "hidden". Defaults: first column = title, others = field.
   */
  mobile?: "title" | "status" | "field" | "hidden";
  /** Label used in mobile cards when `header` is not a string. */
  mobileLabel?: string;
}

export interface SortState {
  key: string;
  dir: "asc" | "desc";
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  caption,
  loading,
  error,
  onRetry,
  empty,
  sort,
  onSortChange,
  selectable,
  selected,
  onSelectedChange,
  batchActions,
  toolbar,
  footer,
  density = "default",
  rowHref,
  onRowClick,
  rowActions,
  mobileCard,
  minWidth = 640,
  className,
  rowLabel,
  isRowActive,
}: {
  columns: DataColumn<T>[];
  rows: T[] | undefined;
  rowKey: (row: T) => string | number;
  caption: string;
  loading?: boolean;
  error?: unknown;
  onRetry?: () => void;
  /** Rendered inside the panel when rows is empty (use <EmptyState bordered={false} />). */
  empty?: React.ReactNode;
  sort?: SortState | null;
  onSortChange?: (s: SortState) => void;
  selectable?: boolean;
  selected?: (string | number)[];
  onSelectedChange?: (keys: (string | number)[]) => void;
  /** Batch actions shown in place of the toolbar when any row is selected. */
  batchActions?: React.ReactNode;
  /** Filters bar / toolbar above the table. */
  toolbar?: React.ReactNode;
  /** Usually <Pagination inPanel />. */
  footer?: React.ReactNode;
  density?: "compact" | "default" | "comfortable";
  /** Mobile cards link to detail with a chevron. */
  rowHref?: (row: T) => string | undefined;
  onRowClick?: (row: T) => void;
  /** Trailing actions cell (one ghost action + overflow). */
  rowActions?: (row: T) => React.ReactNode;
  /** Fully custom mobile card; pass `null` to always show the table (it then scrolls horizontally). */
  mobileCard?: ((row: T) => React.ReactNode) | null;
  minWidth?: number;
  className?: string;
  /** Accessible name for a row's checkbox. */
  rowLabel?: (row: T) => string;
  /** Highlights a row (e.g. the one open in a split view). */
  isRowActive?: (row: T) => boolean;
}) {
  const sel = new Set(selected ?? []);
  const list = rows ?? [];
  const allKeys = list.map(rowKey);
  const allSelected = allKeys.length > 0 && allKeys.every((k) => sel.has(k));
  const rowH = density === "compact" ? "h-8" : density === "comfortable" ? "h-12" : "h-10";
  const cards = mobileCard !== null;
  const toggle = (k: string | number) => onSelectedChange?.(sel.has(k) ? [...sel].filter((x) => x !== k) : [...sel, k]);

  const bar =
    selectable && sel.size > 0 ? (
      <div className="flex min-h-12 flex-wrap items-center gap-2 border-b border-border bg-primary-subtle px-4 py-2 text-sm">
        <span className="tabular font-medium text-ink">{sel.size} selected</span>
        {batchActions}
        <Button variant="ghost" size="sm" className="ml-auto" onClick={() => onSelectedChange?.([])}>
          Clear selection
        </Button>
      </div>
    ) : toolbar ? (
      <div className="border-b border-border px-4 py-3">{toolbar}</div>
    ) : null;

  const mobileTitle = columns.find((c) => c.mobile === "title") ?? columns[0];
  const mobileStatus = columns.find((c) => c.mobile === "status");
  const mobileFields = columns.filter((c) => c !== mobileTitle && c !== mobileStatus && c.mobile !== "hidden").slice(0, 3);

  const checkbox = (row: T, k: string | number, extra?: string) => (
    <input
      type="checkbox"
      aria-label={rowLabel ? `Select ${rowLabel(row)}` : "Select row"}
      checked={sel.has(k)}
      onChange={() => toggle(k)}
      onClick={(e) => e.stopPropagation()}
      className={cn("size-4 rounded-sm accent-primary", extra)}
    />
  );

  return (
    <section className={cn("min-w-0 rounded-lg border border-border bg-surface", className)} aria-label={caption}>
      {bar}
      {loading ? (
        <TableSkeleton columns={Math.min(columns.length, 6)} />
      ) : error ? (
        <div className="p-4">
          <ErrorState error={error} onRetry={onRetry} />
        </div>
      ) : list.length === 0 ? (
        <div>{empty ?? <EmptyState bordered={false} title="Nothing here yet" />}</div>
      ) : (
        <>
          <div className={cn("overflow-x-auto", cards && "hidden md:block")}>
            <AstryxTable className="w-full border-collapse text-left text-sm" style={{ minWidth }}>
              <caption className="sr-only">{caption}</caption>
              <TableHeader className="border-b border-border bg-subtle">
                <TableRow>
                  {selectable && (
                    <TableHeaderCell scope="col" className="h-9 w-10 pl-5 pr-1">
                      <input
                        type="checkbox"
                        aria-label="Select all rows"
                        checked={allSelected}
                        onChange={() => onSelectedChange?.(allSelected ? [] : allKeys)}
                        className="size-4 rounded-sm accent-primary"
                      />
                    </TableHeaderCell>
                  )}
                  {columns.map((c, i) => {
                    const sorted = sort?.key === c.key ? sort.dir : null;
                    const Icon = sorted === "asc" ? ChevronUp : sorted === "desc" ? ChevronDown : ChevronsUpDown;
                    return (
                      <TableHeaderCell
                        key={c.key}
                        scope="col"
                        aria-sort={sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : c.sortable ? "none" : undefined}
                        className={cn(
                          "h-9 px-3 font-medium whitespace-nowrap text-muted",
                          i === 0 && !selectable && "pl-5",
                          i === 0 && "sticky left-0 z-[1] bg-subtle lg:static",
                          c.numeric && "text-right",
                          c.headerClassName,
                        )}
                      >
                        {c.sortable && onSortChange ? (
                          <button
                            type="button"
                            onClick={() => onSortChange({ key: c.key, dir: sorted === "asc" ? "desc" : "asc" })}
                            className={cn("inline-flex items-center gap-1 rounded-sm hover:text-ink", c.numeric && "flex-row-reverse", sorted && "text-ink")}
                          >
                            {c.header}
                            <Icon className={cn("size-3.5", !sorted && "text-faint")} strokeWidth={1.75} aria-hidden />
                          </button>
                        ) : (
                          c.header
                        )}
                      </TableHeaderCell>
                    );
                  })}
                  {rowActions && (
                    <TableHeaderCell scope="col" className="h-9 pr-5">
                      <span className="sr-only">Actions</span>
                    </TableHeaderCell>
                  )}
                </TableRow>
              </TableHeader>
              <TableBody>
                {list.map((row) => {
                  const k = rowKey(row);
                  const isSel = sel.has(k) || !!isRowActive?.(row);
                  return (
                    <TableRow
                      key={k}
                      aria-selected={selectable ? sel.has(k) : undefined}
                      onClick={onRowClick ? () => onRowClick(row) : undefined}
                      className={cn(
                        "border-b border-border bg-surface transition-colors duration-(--duration-fast) last:border-b-0",
                        isSel ? "bg-primary-subtle" : "hover:bg-hover",
                        onRowClick && "cursor-pointer",
                      )}
                    >
                      {selectable && <TableCell className={cn(rowH, "w-10 pl-5 pr-1")}>{checkbox(row, k)}</TableCell>}
                      {columns.map((c, i) => (
                        <TableCell
                          key={c.key}
                          className={cn(
                            rowH,
                            "px-3 py-1.5 align-middle text-ink",
                            i === 0 && !selectable && "pl-5",
                            i === 0 && "sticky left-0 z-[1] bg-inherit lg:static",
                            c.numeric && "num tabular",
                            c.className,
                          )}
                        >
                          {c.cell(row)}
                        </TableCell>
                      ))}
                      {rowActions && (
                        <TableCell className={cn(rowH, "pl-3 pr-5 text-right whitespace-nowrap")} onClick={(e) => e.stopPropagation()}>
                          <div className="inline-flex items-center gap-1">{rowActions(row)}</div>
                        </TableCell>
                      )}
                    </TableRow>
                  );
                })}
              </TableBody>
            </AstryxTable>
          </div>

          {cards && (
            <ul className="divide-y divide-border md:hidden">
              {list.map((row) => {
                const k = rowKey(row);
                if (mobileCard) return <li key={k}>{mobileCard(row)}</li>;
                const href = rowHref?.(row);
                const content = (
                  <div className="flex items-start gap-3 px-4 py-3">
                    {selectable && checkbox(row, k, "mt-1")}
                    <div className="min-w-0 flex-1">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0 font-medium wrap-anywhere text-ink">{mobileTitle.cell(row)}</div>
                        {mobileStatus && <div className="shrink-0">{mobileStatus.cell(row)}</div>}
                      </div>
                      {mobileFields.length > 0 && (
                        <dl className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm">
                          {mobileFields.map((c) => (
                            <div key={c.key} className="min-w-0">
                              <dt className="text-xs text-muted">{c.mobileLabel ?? (typeof c.header === "string" ? c.header : c.key)}</dt>
                              <dd className={cn("truncate text-ink", c.numeric && "tabular")}>{c.cell(row)}</dd>
                            </div>
                          ))}
                        </dl>
                      )}
                      {rowActions && !href && <div className="mt-2 flex flex-wrap gap-1">{rowActions(row)}</div>}
                    </div>
                    {href && <ChevronRight className="mt-0.5 size-4 shrink-0 text-faint" strokeWidth={1.75} aria-hidden />}
                  </div>
                );
                return (
                  <li key={k} className={cn((sel.has(k) || isRowActive?.(row)) && "bg-primary-subtle")}>
                    {href ? (
                      <Link href={href} className="block hover:bg-hover">
                        {content}
                      </Link>
                    ) : onRowClick ? (
                      <div
                        role="button"
                        tabIndex={0}
                        onClick={() => onRowClick(row)}
                        onKeyDown={(e) => e.key === "Enter" && onRowClick(row)}
                        className="hover:bg-hover"
                      >
                        {content}
                      </div>
                    ) : (
                      content
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
      {footer}
    </section>
  );
}

/* ------------------------------------------------------------------ Filters bar (3.11) */

export interface AppliedFilter {
  key: string;
  label: string;
  value: string;
  onRemove: () => void;
}

/**
 * DESIGN_SPEC 3.11. Left: search + filter controls. Right: sort, view toggle, Export.
 * Applied filters as removable chips + Clear all + result count. URL syncing is the caller's job.
 */
export function FiltersBar({
  search,
  onSearchChange,
  searchPlaceholder = "Search",
  filters,
  end,
  applied,
  onClearAll,
  resultCount,
  resultNoun = "results",
  className,
}: {
  search?: string;
  onSearchChange?: (v: string) => void;
  searchPlaceholder?: string;
  /** Filter controls (secondary sm buttons, compact selects). */
  filters?: React.ReactNode;
  /** Right side: sort select, view toggle, Export. */
  end?: React.ReactNode;
  applied?: AppliedFilter[];
  onClearAll?: () => void;
  resultCount?: number | null;
  resultNoun?: string;
  className?: string;
}) {
  const showRow2 = (applied && applied.length > 0) || (resultCount !== undefined && resultCount !== null);
  return (
    <div className={cn("space-y-3", className)}>
      <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex min-w-0 flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
          {onSearchChange && (
            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" strokeWidth={1.75} aria-hidden />
              <input
                type="search"
                value={search ?? ""}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder={searchPlaceholder}
                aria-label={searchPlaceholder}
                className="h-8 w-full rounded-md border border-border-strong bg-surface pl-9 pr-3 text-sm text-ink placeholder:text-faint hover:border-faint focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15"
              />
            </div>
          )}
          {filters && <div className="flex flex-wrap items-center gap-2">{filters}</div>}
        </div>
        {end && <div className="flex flex-wrap items-center gap-2 lg:shrink-0">{end}</div>}
      </div>
      {showRow2 && (
        <div className="flex flex-wrap items-center gap-2">
          {applied?.map((f) => <FilterChip key={f.key} label={f.label} value={f.value} onRemove={f.onRemove} />)}
          {applied && applied.length > 0 && onClearAll && (
            <Button variant="link" className="text-sm" onClick={onClearAll}>
              Clear all
            </Button>
          )}
          {resultCount !== undefined && resultCount !== null && (
            <span className="tabular ml-auto text-sm text-muted">
              {resultCount.toLocaleString("en-PK")} {resultNoun}
            </span>
          )}
        </div>
      )}
    </div>
  );
}

export function FilterChip({ label, value, onRemove }: { label: string; value: string; onRemove: () => void }) {
  return (
    <span className="inline-flex h-6 items-center gap-1 rounded-sm bg-hover pl-2 pr-0.5 text-sm text-ink-2">
      <span className="text-muted">{label}:</span> {value}
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Remove filter ${label}: ${value}`}
        className="inline-flex size-5 items-center justify-center rounded-sm text-muted hover:bg-border hover:text-ink"
      >
        <X className="size-3.5" strokeWidth={1.75} aria-hidden />
      </button>
    </span>
  );
}

/** Compact select for filter bars / sort (h-8, text-sm). */
export function CompactSelect({
  label,
  value,
  onChange,
  options,
  hideLabel,
  className,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
  hideLabel?: boolean;
  className?: string;
}) {
  return (
    <label className={cn("inline-flex items-center gap-2 text-sm text-muted", className)}>
      <span className={cn(hideLabel && "sr-only")}>{label}</span>
      <span className="relative">
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="h-8 appearance-none rounded-md border border-border-strong bg-surface pl-3 pr-8 text-sm text-ink hover:bg-hover focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15"
        >
          {options.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 size-4 -translate-y-1/2 text-muted" strokeWidth={1.75} aria-hidden />
      </span>
    </label>
  );
}

export type { Crumb };
export { Breadcrumbs };
