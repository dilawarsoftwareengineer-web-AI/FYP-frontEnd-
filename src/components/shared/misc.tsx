"use client";

import { useState } from "react";
import { Badge, type BadgeTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { humanize, NOT_AVAILABLE } from "@/lib/utils";

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-ink sm:text-2xl">{title}</h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

const BADGE_TONE: Record<string, BadgeTone> = {
  verified: "success",
  partially_verified: "warning",
  pending: "info",
  unverified: "neutral",
  not_verified: "neutral",
  rejected: "danger",
};

export function VerificationBadge({ badge }: { badge: string | null | undefined }) {
  if (!badge) return <Badge>Unverified</Badge>;
  return <Badge tone={BADGE_TONE[badge] ?? "neutral"}>{humanize(badge)}</Badge>;
}

export function TierBadge({ tier }: { tier: string | null | undefined }) {
  if (!tier) return <span className="text-xs text-muted">No tier</span>;
  return (
    <Badge tone="neutral">{humanize(tier)}</Badge>
  );
}

const STATUS_TONE: Record<string, BadgeTone> = {
  passed: "success",
  approved: "success",
  resolved: "success",
  active: "success",
  processing: "info",
  uploaded: "info",
  pending: "info",
  open: "warning",
  needs_review: "warning",
  failed: "danger",
  rejected: "danger",
  unreadable: "danger",
  suspended: "danger",
  confirmed: "danger",
  dismissed: "neutral",
  accepted: "success",
  declined: "neutral",
  processed: "success",
  removed: "danger",
  high: "danger",
  medium: "warning",
  low: "neutral",
};

export function StatusBadge({ status }: { status: string | null | undefined }) {
  if (!status) return <Badge>{NOT_AVAILABLE}</Badge>;
  return <Badge tone={STATUS_TONE[status] ?? "neutral"}>{humanize(status)}</Badge>;
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-muted">{label}</p>
      <p className="tabular mt-1.5 text-xl font-semibold text-ink">{value}</p>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

export function Pagination({ page, size, total, onPage }: { page: number; size: number; total: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / size));
  if (total <= size) return null;
  return (
    <nav aria-label="Pagination" className="mt-4 flex items-center justify-between text-sm text-muted">
      <span className="tabular">
        Page {page} of {pages} · {total} results
      </span>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          Previous
        </Button>
        <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Next
        </Button>
      </div>
    </nav>
  );
}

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
            variant={destructive ? "danger" : "primary"}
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

/** Simple responsive table: scrolls horizontally on narrow viewports. */
export function Table({ head, children, caption }: { head: string[]; children: React.ReactNode; caption?: string }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-surface">
      <table className="w-full min-w-[560px] text-left text-sm">
        {caption && <caption className="sr-only">{caption}</caption>}
        <thead className="border-b border-border bg-page text-xs uppercase tracking-wide text-muted">
          <tr>
            {head.map((h) => (
              <th key={h} scope="col" className="px-4 py-2.5 font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">{children}</tbody>
      </table>
    </div>
  );
}

export function Td({ children, className }: { children: React.ReactNode; className?: string }) {
  return <td className={"px-4 py-3 align-top " + (className ?? "")}>{children}</td>;
}
