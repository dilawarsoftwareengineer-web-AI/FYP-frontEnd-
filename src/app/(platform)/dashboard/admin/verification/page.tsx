"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { FileCheck2, FileText } from "lucide-react";
import { adminApi, adminBatchApi, adminExtraApi, adminReportsApi, batchSummary } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { BusinessProfile } from "@/lib/api/types";
import { DataTable, PageHeader, Pagination, StatusBadge, TierBadge, VerificationBadge, type DataColumn } from "@/components/shared/misc";
import { EmptyState, QueryState, TableSkeleton } from "@/components/shared/states";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { formatDateTime, formatPercentage, humanize, NOT_AVAILABLE } from "@/lib/utils";
import { DecisionDialog, type DecisionValues } from "@/components/verification/decision-dialog";
import { ReviewPanel } from "@/components/verification/review-panel";
import { WarningLists } from "@/components/verification/warning-lists";
import { ComparisonTable, stateLine } from "@/components/verification/comparison";
import { OfficialChecksAdmin } from "@/components/verification/official-checks-admin";
import { Observations } from "@/components/verification/observations";
import { PreviewPane } from "@/components/verification/preview-pane";
import { Select } from "@/components/ui/select";

const waitingFor = (since: string) => {
  const days = Math.floor((Date.now() - new Date(since).getTime()) / 86_400_000);
  return days < 1 ? "Waiting since today" : `Waiting ${days} ${days === 1 ? "day" : "days"}`;
};

type BadgeTab = "awaiting" | "escalated" | "pending" | "not_verified" | "verified" | "all";
type Decision = "approve" | "reject";

/** Rule checks and a wrong-category upload ask for review; neither is a sign of fraud. */
const isFraudSign = (f: { indicator: string }) => !f.indicator.startsWith("check_") && !f.indicator.startsWith("wrong_document_type");
function OcrFields({ fields }: { fields: Record<string, number> | null }) {
  const entries = Object.entries(fields ?? {});
  if (entries.length === 0) return <span className="text-muted">No fields extracted</span>;
  return (
    <ul className="space-y-0.5">
      {entries.map(([k, v]) => (
        <li key={k} className="flex justify-between gap-3"><span>{humanize(k)}</span><span className="tabular text-ink">{formatPercentage(v * 100, 0)}</span></li>
      ))}
    </ul>
  );
}

type Previewed = { id: number; label: string };

function Evidence({ businessId, onDocumentSet, onPreview }: { businessId: number; onDocumentSet: (key?: string, revision?: number) => void; onPreview: (p: Previewed) => void }) {
  const qc = useQueryClient();
  const [reupload, setReupload] = useState<{ id: number; label: string } | null>(null);
  const requestReupload = useMutation({
    mutationFn: ({ id, v }: { id: number; v: DecisionValues }) => adminReportsApi.requestReupload(businessId, id, v),
    onSuccess: () => {
      toast.success("Re-upload requested. The business has been notified and the badge is now Pending.");
      setReupload(null);
      qc.invalidateQueries({ queryKey: ["admin", "evidence-detail", businessId] });
      qc.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const [review, setReview] = useState<{ id: number; label: string; decision: "approve" | "reject" } | null>(null);
  const reviewDocument = useMutation({
    mutationFn: ({ id, decision, v }: { id: number; decision: "approve" | "reject"; v: DecisionValues }) => adminExtraApi.reviewDocument(id, decision, v),
    onSuccess: () => {
      toast.success("Decision recorded for this document. The business has been notified.");
      setReview(null);
      qc.invalidateQueries({ queryKey: ["admin", "evidence-detail", businessId] });
      qc.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const q = useQuery({ queryKey: ["admin", "evidence-detail", businessId], queryFn: () => adminExtraApi.evidenceDetail(businessId) });
  const documentSet = q.data?.document_set;
  const revision = q.data?.decision_revision;
  useEffect(() => onDocumentSet(documentSet, revision), [documentSet, revision, onDocumentSet]);
  return (
    <>
    <QueryState
      query={q}
      loading={<TableSkeleton rows={3} columns={5} label="Loading documents" />}
      errorTitle="Could not load documents"
      isEmpty={(d) => d.documents.length === 0}
      empty={<EmptyState bordered={false} icon={FileText} title="No documents uploaded" description="The business has not submitted verification documents yet." />}
    >
      {(d) => (
        <>
        {d.fraud_indicators.some(isFraudSign) && (
          <div className="mb-3 rounded-lg border border-border bg-sunken px-4 py-3 text-sm">
            <p className="font-medium text-danger">Fraud checks flagged these documents</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-5 text-ink">
              {d.fraud_indicators.filter(isFraudSign).map((f) => <li key={f.indicator}>{humanize(f.indicator)} ({f.severity} severity)</li>)}
            </ul>
          </div>
        )}
        <p className="mb-2 text-sm text-ink">NTN entered by the business: {d.ntn_number ?? "not entered"}</p>
        {d.income_tax_exception && <p className="mb-2 text-sm text-ink">Why no tax return applies (stated by the business): {d.income_tax_exception}</p>}
        <ul aria-label="Uploaded verification documents with OCR results" className="divide-y divide-border rounded-lg border border-border">
          {d.documents.map((doc) => {
            const r = d.results.find((x) => x.document_id === doc.document_id);
            const label = humanize(doc.doc_type);
            const state = d.current.find((c) => c.document_id === doc.document_id);
            return (
              <li key={doc.document_id} className="space-y-3 px-4 py-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-medium text-ink">{label}</p>
                    <p className="text-xs wrap-anywhere text-muted">{doc.original_filename ?? ""} · {formatDateTime(doc.uploaded_at)}</p>
                    {doc.message && <p className="mt-1 text-xs text-muted">{doc.message}</p>}
                    <p className="mt-1 text-xs font-medium text-ink">{state ? stateLine(state) : "Replaced by a newer version"}</p>
                  </div>
                  <StatusBadge dot status={doc.status} />
                </div>
                {r?.findings?.length ? (
                  <ul className="space-y-1 rounded-md bg-danger-bg px-3 py-2 text-sm text-danger">
                    {r.findings.map((x) => <li key={x.code}>{x.message}</li>)}
                  </ul>
                ) : null}
                <Observations category={r?.category} codes={r?.codes} />
                {state && <ComparisonTable rows={state.comparison} label={label} />}
                <dl className="grid gap-3 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-muted">Average field similarity</dt>
                    <dd className="tabular text-ink">
                      {r?.similarity == null ? NOT_AVAILABLE : formatPercentage(r.similarity * 100, 0)}
                      {r?.rules_total ? <span className="block text-xs text-muted">{r.rules_passed ?? 0}/{r.rules_total} rules passed</span> : null}
                      {r?.ocr_engine && <span className="block text-xs text-muted">{r.ocr_engine}</span>}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted">Extracted field match</dt>
                    <dd>{r ? <OcrFields fields={r.field_similarities} /> : <span className="text-muted">Not processed yet</span>}</dd>
                  </div>
                  {r?.extracted && Object.keys(r.extracted).length > 0 && (
                    <div className="sm:col-span-2">
                      <dt className="text-muted">Extracted values</dt>
                      <dd className="wrap-anywhere text-ink">{Object.entries(r.extracted).map(([k, v]) => `${humanize(k)}: ${v}`).join(" · ")}</dd>
                    </div>
                  )}
                </dl>
                <div className="flex flex-wrap gap-1">
                  <Button size="sm" variant="secondary" onClick={() => onPreview({ id: doc.document_id, label })} aria-label={`Preview ${label}`}>Redacted preview</Button>
                  {state && (
                    <>
                      <Button size="sm" variant="ghost" onClick={() => setReview({ id: doc.document_id, label, decision: "approve" })} aria-label={`Approve ${label}`}>Approve</Button>
                      <Button size="sm" variant="ghost" onClick={() => setReview({ id: doc.document_id, label, decision: "reject" })} aria-label={`Reject ${label}`}>Reject</Button>
                      <Button size="sm" variant="ghost" onClick={() => setReupload({ id: doc.document_id, label })} aria-label={`Request re-upload of ${label}`}>Re-upload</Button>
                    </>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
        </>
      )}
    </QueryState>
    <h3 className="mb-2 mt-4 text-sm font-medium text-ink">Checks, history and decisions</h3>
    <ReviewPanel businessId={businessId} documents={(q.data?.documents ?? []).map((d) => ({ document_id: d.document_id, doc_type: d.doc_type }))} />
    <DecisionDialog
      decision={review?.decision ?? null}
      title={review ? `${review.decision === "approve" ? "Approve" : "Reject"} ${review.label}` : ""}
      confirmLabel={review?.decision === "approve" ? "Approve document" : "Reject document"}
      loading={reviewDocument.isPending}
      onClose={() => setReview(null)}
      onConfirm={(v) => review && reviewDocument.mutate({ id: review.id, decision: review.decision, v })}
    />
    <DecisionDialog
      decision={reupload ? "resubmission" : null}
      title={reupload ? `Request a new ${reupload.label} document` : ""}
      confirmLabel="Request re-upload"
      loading={requestReupload.isPending}
      onClose={() => setReupload(null)}
      onConfirm={(v) => reupload && requestReupload.mutate({ id: reupload.id, v })}
    />
    </>
  );
}

function Detail({ b, onDecide, onEscalate, onDocumentSet, onPreview }: { b: BusinessProfile; onDecide: (d: Decision) => void; onEscalate: () => void; onDocumentSet: (key?: string, revision?: number) => void; onPreview: (p: Previewed) => void }) {
  return (
    <Card as="section" aria-labelledby="ver-detail">
      <CardHeader
        titleId="ver-detail"
        title={b.name}
        description={`${b.sector ?? NOT_AVAILABLE} · Updated ${formatDateTime(b.updated_at)}`}
        actions={<Link href={`/dashboard/businesses/${b.business_id}`} className="text-sm text-primary hover:underline">Open profile</Link>}
      />
      <CardContent className="space-y-4">
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
          <div><dt className="text-muted">Badge</dt><dd className="mt-1"><VerificationBadge badge={b.badge} /></dd></div>
          <div><dt className="text-muted">Tier</dt><dd className="mt-1"><TierBadge tier={b.tier} /></dd></div>
          <div><dt className="text-muted">Trust Score</dt><dd className="tabular mt-1 font-medium text-ink">{b.trust_score ?? NOT_AVAILABLE}{b.trust_score != null && <span className="text-muted"> / 100</span>}</dd></div>
        </dl>
        <div>
          <h3 className="mb-2 text-sm font-medium text-ink">Documents and OCR results</h3>
          <Evidence key={b.business_id} businessId={b.business_id} onDocumentSet={onDocumentSet} onPreview={onPreview} />
        </div>
        <div>
          <h3 className="mb-2 text-sm font-medium text-ink">Official checks</h3>
          <OfficialChecksAdmin key={b.business_id} businessId={b.business_id} />
        </div>
      </CardContent>
      <CardFooter className="flex flex-wrap justify-end gap-2">
        <Button variant="ghost" className="mr-auto" onClick={onEscalate}>Escalate</Button>
        <Button variant="danger" onClick={() => onDecide("reject")}>Reject</Button>
        <Button onClick={() => onDecide("approve")}>Approve</Button>
      </CardFooter>
    </Card>
  );
}

export default function AdminVerificationPage() {
  return (
    <Suspense fallback={<TableSkeleton rows={3} columns={2} label="Loading the queue" />}>
      <VerificationQueue />
    </Suspense>
  );
}

function VerificationQueue() {
  const qc = useQueryClient();
  // A notification links here with the business it is about.
  const linked = Number(useSearchParams().get("business")) || null;
  const [badge, setBadge] = useState<BadgeTab>("awaiting");
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);
  const [activeId, setActiveId] = useState<number | null>(linked);
  const [seen, setSeen] = useState<{ documentSet?: string; revision?: number }>({});
  const onSeen = useCallback((documentSet?: string, revision?: number) => setSeen({ documentSet, revision }), []);
  const [action, setAction] = useState<{ b: BusinessProfile; decision: Decision } | null>(null);
  const [selected, setSelected] = useState<(string | number)[]>([]);
  const [previewed, setPreviewed] = useState<(Previewed & { business: number }) | null>(null);
  const [reason, setReason] = useState("");
  const [age, setAge] = useState("");
  const [sort, setSort] = useState("waiting");
  const [batch, setBatch] = useState<Decision | null>(null);
  const detailRef = useRef<HTMLDivElement>(null);
  const [escalating, setEscalating] = useState<BusinessProfile | null>(null);
  const escalate = useMutation({
    mutationFn: ({ b, v }: { b: BusinessProfile; v: DecisionValues }) => adminReportsApi.escalate(b.business_id, v),
    onSuccess: () => {
      toast.success("Escalated. It is listed under Escalated until another decision is recorded.");
      setEscalating(null);
      qc.invalidateQueries({ queryKey: ["admin"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const q = useQuery({
    queryKey: ["admin", "verifications", badge === "all" ? "" : badge, page, size, sort, reason, age],
    queryFn: () => adminApi.verifications({ badge: badge === "all" ? undefined : badge, page, size, sort, reason: reason || undefined, waiting_days: age || undefined }),
    placeholderData: keepPreviousData,
  });
  const override = useMutation({
    mutationFn: ({ b, decision, v }: { b: BusinessProfile; decision: Decision; v: DecisionValues }) => adminApi.override(b.business_id, decision, { ...v, document_set: seen.documentSet, seen_decision: seen.revision }),
    onSuccess: (r) => {
      toast.success(`Decision recorded. Badge: ${humanize(r.badge)}.`);
      setAction(null);
      setActiveId(null);
      qc.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      qc.invalidateQueries({ queryKey: ["admin", "evidence-detail"] }); // a refused decision means the case changed
    },
  });
  const batchOverride = useMutation({
    mutationFn: ({ decision, v }: { decision: Decision; v: DecisionValues }) => adminBatchApi.override(selected.map(Number), decision, v),
    onSuccess: (r) => {
      (r.failed.length ? toast.warning : toast.success)(batchSummary(r, "business"));
      setBatch(null);
      setSelected([]);
      setActiveId(null);
      qc.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const items = useMemo(() => q.data?.items ?? [], [q.data]);
  const listed = items.find((b) => b.business_id === activeId) ?? null;
  // A linked business may sit on another tab or page by now (already decided, for example).
  const linkedDetail = useQuery({
    queryKey: ["admin", "evidence-detail", activeId],
    queryFn: () => adminExtraApi.evidenceDetail(activeId as number),
    enabled: activeId !== null && activeId === linked && !listed && !q.isPending,
  });
  const active = listed ?? (activeId === linked ? (linkedDetail.data?.business ?? null) : null);
  // A preview belongs to the business it was opened from.
  const preview = previewed && previewed.business === active?.business_id ? previewed : null;
  const filtered = !!(reason || age);

  const open = (b: BusinessProfile) => {
    setActiveId(b.business_id);
    // Below 1280 the detail stacks under the list; bring it into view.
    if (window.matchMedia("(max-width: 1279px)").matches) requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  };

  // J / K moves between queue items (spec 4.11).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (action || e.metaKey || e.ctrlKey || e.altKey || (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)))) return;
      const k = e.key.toLowerCase();
      if ((k !== "j" && k !== "k") || items.length === 0) return;
      const i = items.findIndex((b) => b.business_id === activeId);
      const next = k === "j" ? Math.min(items.length - 1, i + 1) : Math.max(0, i < 0 ? 0 : i - 1);
      setActiveId(items[next].business_id);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [items, activeId, action]);

  // Two columns so the queue fits its narrow panel without scrolling.
  const columns: DataColumn<BusinessProfile>[] = [
    {
      key: "name",
      header: "Business",
      mobile: "title",
      cell: (b) => (
        <span className="block min-w-0">
          <span className="block font-medium text-ink">{b.name}</span>
          <span className="block text-xs text-muted">{b.sector ?? NOT_AVAILABLE} · Updated {formatDateTime(b.updated_at)}</span>
          {b.waiting_since && <span className="block text-xs text-warning">{waitingFor(b.waiting_since)}</span>}
        </span>
      ),
    },
    { key: "badge", header: "Badge", mobile: "status", cell: (b) => <VerificationBadge dot badge={b.badge} /> },
  ];

  return (
    <>
      <PageHeader
        title="Document verification"
        meta="Review OCR results, then approve or reject. Every decision requires a reason and is audited (FR-12.2)."
        tabs={
          <Tabs<BadgeTab>
            label="Verification queue"
            idBase="ver-badge"
            value={badge}
            onChange={(v) => { setBadge(v); setPage(1); setActiveId(null); setSelected([]); }}
            items={[
              { value: "awaiting", label: "Awaiting review", count: badge === "awaiting" ? q.data?.total : undefined },
              { value: "escalated", label: "Escalated" },
              { value: "pending", label: "Badge pending" },
              { value: "not_verified", label: "Not verified" },
              { value: "verified", label: "Verified" },
              { value: "all", label: "All" },
            ]}
          />
        }
      />
      <div className="mb-4 flex flex-wrap items-end gap-3 [&>div]:w-full sm:[&>div]:w-56" role="group" aria-label="Queue filters">
        <Select label="Order" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}
          options={[{ value: "waiting", label: "Longest waiting first" }, { value: "updated", label: "Recently updated" }]} />
        <Select label="Waiting on" value={reason} onChange={(e) => { setReason(e.target.value); setPage(1); }}
          options={[{ value: "", label: "Anything" }, { value: "admin_review", label: "Administrator review" }, { value: "owner_action", label: "Business action" }, { value: "unreadable", label: "Unreadable file" }]} />
        <Select label="Waiting at least" value={age} onChange={(e) => { setAge(e.target.value); setPage(1); }}
          options={[{ value: "", label: "Any time" }, { value: "1", label: "1 day" }, { value: "3", label: "3 days" }, { value: "7", label: "7 days" }]} />
        {filtered && <Button size="sm" variant="ghost" onClick={() => { setReason(""); setAge(""); setPage(1); }}>Clear filters</Button>}
      </div>
      <div className={preview ? "grid grid-cols-1 gap-4 2xl:grid-cols-[minmax(14rem,1fr)_minmax(0,2fr)_minmax(0,2fr)]" : "grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]"}>
        <DataTable
          caption="Businesses in the verification queue"
          columns={columns}
          rows={items}
          rowKey={(b) => b.business_id}
          loading={q.isPending}
          error={q.isError ? q.error : undefined}
          onRetry={() => q.refetch()}
          minWidth={0}
          onRowClick={open}
          isRowActive={(b) => b.business_id === activeId}
          selectable
          selected={selected}
          onSelectedChange={setSelected}
          rowLabel={(b) => b.name}
          batchActions={
            <>
              <Button size="sm" onClick={() => setBatch("approve")}>Approve selected</Button>
              <Button size="sm" variant="danger" onClick={() => setBatch("reject")}>Reject selected</Button>
            </>
          }
          empty={<EmptyState bordered={false} icon={FileCheck2} title={filtered ? "Nothing matches these filters" : badge === "awaiting" ? "Queue is clear" : "No businesses here"} description={!filtered && badge === "awaiting" ? "There are no verifications waiting for review." : undefined} />}
          rowActions={(b) => (
            <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); open(b); }} aria-label={`Review ${b.name}`}>Review</Button>
          )}
          footer={q.data && q.data.total > 0 ? <Pagination inPanel page={q.data.page} size={q.data.size} total={q.data.total} onPage={(p) => { setPage(p); setActiveId(null); }} onSizeChange={(s) => { setSize(s); setPage(1); }} /> : undefined}
        />
        {preview && (
          <div className="min-w-0 2xl:sticky 2xl:top-20 2xl:self-start">
            <PreviewPane key={preview.id} documentId={preview.id} label={preview.label} onClose={() => setPreviewed(null)} />
          </div>
        )}
        <div ref={detailRef} className="min-w-0 scroll-mt-20 2xl:self-start">
          {active ? (
            <Detail b={active} onEscalate={() => setEscalating(active)} onDocumentSet={onSeen} onPreview={(p) => setPreviewed({ ...p, business: active.business_id })} onDecide={(decision) => setAction({ b: active, decision })} />
          ) : items.length > 0 ? (
            <EmptyState icon={FileText} title="Select a business to review" description="Choose an item from the queue. Press J and K to move between items." />
          ) : null}
        </div>
      </div>
      <DecisionDialog
        decision={action?.decision ?? null}
        title={action ? `${action.decision === "approve" ? "Approve" : "Reject"} verification for ${action.b.name}` : ""}
        confirmLabel={action?.decision === "approve" ? "Approve verification" : "Reject verification"}
        loading={override.isPending}
        onClose={() => setAction(null)}
        onConfirm={(v) => action && override.mutate({ ...action, v })}
      />
      <DecisionDialog
        decision={escalating ? "escalate" : null}
        title={escalating ? `Escalate ${escalating.name}` : ""}
        confirmLabel="Escalate"
        loading={escalate.isPending}
        onClose={() => setEscalating(null)}
        onConfirm={(v) => escalating && escalate.mutate({ b: escalating, v })}
      />
      <DecisionDialog
        decision={batch}
        internal={false}
        title={batch ? `${batch === "approve" ? "Approve" : "Reject"} ${selected.length} verification${selected.length === 1 ? "" : "s"}` : ""}
        confirmLabel={batch === "approve" ? "Approve selected" : "Reject selected"}
        loading={batchOverride.isPending}
        onClose={() => setBatch(null)}
        onConfirm={(v) => batch && batchOverride.mutate({ decision: batch, v })}
      />
      <div className="mt-4">
        <WarningLists />
      </div>
    </>
  );
}
