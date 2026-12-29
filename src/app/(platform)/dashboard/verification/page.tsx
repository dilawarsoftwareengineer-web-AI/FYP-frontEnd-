"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { verificationApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { DocType, VerificationSection, VerificationStatus } from "@/lib/api/types";
import { PageHeader, StatusBadge, Table, Td } from "@/components/shared/misc";
import { ErrorState, KpiSkeleton, TableSkeleton } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { cn, formatDateTime, humanize } from "@/lib/utils";
import { checkFile } from "@/lib/validation";
import { SetupProgress } from "@/components/onboarding/setup-progress";
import { useBusinessSetup } from "@/components/onboarding/use-setup-steps";
import { DocumentProgress, progressKind } from "@/components/verification/document-progress";
import { RegistrationPanel } from "@/components/verification/registration-panel";
import { MyVerificationReview } from "@/components/verification/my-review";
import { ComparisonTable, stateLine } from "@/components/verification/comparison";
import { CheckCards } from "@/components/verification/check-cards";
import { AssessmentSummary, ScoreBreakdown } from "@/components/verification/assessment";

const STATUS_LABEL: Record<string, string> = {
  pending: "Pending",
  processing: "Processing",
  under_review: "Under Review",
  verified: "Verified (Document-Based)",
  rejected: "Rejected",
  resubmission_required: "Resubmission Required",
};
const FIELD_LABEL: Record<string, string> = { ntn: "NTN", cnic: "CNIC", registration_no: "Registration number" };
const inputClass =
  "min-h-10 w-full rounded-md border border-border-strong bg-surface px-3 py-2 text-sm text-ink focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15";

type Item = VerificationSection["items"][number];

const fileSize = (bytes: number) => (bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`);

function UploadSlot({ item, showLabel }: { item: Item; showLabel: boolean }) {
  const qc = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const [err, setErr] = useState<string | null>(null);
  const [percent, setPercent] = useState(0);
  const [over, setOver] = useState(false);
  const doc = item.document;
  const refresh = () => qc.invalidateQueries({ queryKey: ["verification"] });
  const upload = useMutation({
    mutationFn: (f: File) => verificationApi.upload(item.doc_type as DocType, f, setPercent),
    onSuccess: () => {
      toast.success(`${item.label} received. It will be read now and sent to an administrator.`);
      refresh();
    },
    onError: (e) => {
      const msg = e instanceof ApiError && e.status === 413 ? "File is too large." : e instanceof ApiError && e.status === 415 ? "Unsupported file type." : errorMessage(e);
      setErr(msg);
      toast.error(msg);
    },
  });
  const remove = useMutation({
    mutationFn: (id: number) => verificationApi.remove(id),
    onSuccess: () => {
      toast.success(`${item.label} removed.`);
      refresh();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const retry = useMutation({
    mutationFn: () => verificationApi.recompute(),
    onSuccess: refresh,
    onError: (e) => toast.error(errorMessage(e)),
  });
  const extracted = Object.entries(doc?.extracted ?? {});
  /** One path for the picker and for a dropped file. */
  const choose = (f: File | undefined) => {
    if (!f || upload.isPending) return;
    const problem = checkFile(f);
    setErr(problem);
    if (!problem) {
      setPercent(0);
      upload.mutate(f);
    }
  };
  return (
    <div
      className={cn("space-y-2 rounded-md border border-dashed p-3", over ? "border-primary bg-primary-subtle" : "border-border")}
      onDragOver={(e) => {
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) setOver(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setOver(false);
        choose(e.dataTransfer.files[0]);
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          {showLabel && <p className="text-sm font-medium text-ink">{item.label}</p>}
          {doc ? (
            <p className="break-all text-xs text-muted">
              {doc.original_filename} · {fileSize(doc.size_bytes)} · {formatDateTime(doc.uploaded_at)}
            </p>
          ) : (
            <p className="text-xs text-muted">No file uploaded.</p>
          )}
          {doc && (
            <p className="mt-1 text-xs font-medium text-ink">
              {stateLine(doc)}
              {doc.counts_toward_score ? " · Counts toward the Trust Score" : " · Supporting evidence, does not change the score"}
            </p>
          )}
        </div>
        {doc ? <StatusBadge status={doc.verification_status} label={STATUS_LABEL[doc.verification_status]} /> : <StatusBadge status="draft" label="Not submitted" />}
      </div>
      <input
        ref={input}
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        className="sr-only"
        tabIndex={-1}
        aria-label={`Choose file for ${item.label}`}
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          choose(f);
        }}
      />
      <DocumentProgress kind={progressKind(doc, upload.isPending)} percent={percent} />
      <div className="flex flex-wrap gap-2">
        <Button size="sm" variant={doc ? "secondary" : "primary"} loading={upload.isPending} loadingLabel="Uploading" aria-label={`${doc ? "Replace" : "Upload"} ${item.label}`} onClick={() => input.current?.click()}>
          {doc ? "Replace" : "Upload"}
        </Button>
        {doc && (
          <a href={verificationApi.fileUrl(doc.document_id)} target="_blank" rel="noreferrer" className="inline-flex min-h-9 items-center px-2 text-sm text-primary hover:underline" aria-label={`Preview ${item.label}`}>
            Preview
          </a>
        )}
        <span className="self-center text-xs text-muted">or drop a file here</span>
        {doc?.removable && (
          <Button size="sm" variant="ghost" loading={remove.isPending} aria-label={`Remove ${item.label}`} onClick={() => window.confirm(`Remove the ${item.label}?`) && remove.mutate(doc.document_id)}>
            Remove
          </Button>
        )}
      </div>
      {err && <p role="alert" className="text-sm text-danger">{err}</p>}
      {doc?.review_reason && (
        <p className={doc.verification_status === "verified" ? "text-sm text-ink-2" : "text-sm text-danger"}>Administrator: {doc.review_reason}</p>
      )}
      {!!doc?.findings.length && (
        <ul className="list-disc space-y-0.5 pl-5 text-sm text-ink-2">
          {doc.findings.map((f) => <li key={f.code}>{f.message}</li>)}
        </ul>
      )}
      {doc?.comparison && <ComparisonTable rows={doc.comparison} label={item.label} />}
      {doc && (doc.delayed || doc.stage === "failed") && (
        <Button size="sm" variant="secondary" loading={retry.isPending} onClick={() => retry.mutate()}>Read it again</Button>
      )}
      {extracted.length > 0 && (
        <details>
          <summary className="cursor-pointer text-xs text-muted hover:text-ink">What was read from the document</summary>
          <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5 text-xs">
            {extracted.map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-muted">{FIELD_LABEL[k] ?? humanize(k)}</dt>
                <dd className="break-words text-ink">{v}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
    </div>
  );
}

/** A single detail saved next to the section it belongs to. */
function DetailField({ field, label, value, placeholder, hint }: { field: "ntn_number" | "business_address" | "income_tax_exception"; label: string; value: string; placeholder: string; hint?: string }) {
  const qc = useQueryClient();
  const [text, setText] = useState(value);
  const save = useMutation({
    mutationFn: () => verificationApi.saveDetails({ [field]: text }),
    onSuccess: () => {
      toast.success(`${label} saved.`);
      qc.invalidateQueries({ queryKey: ["verification"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <form
      className="space-y-1"
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <label htmlFor={field} className="text-xs font-medium text-ink">{label}</label>
      <div className="flex gap-2">
        <input id={field} className={inputClass} value={text} placeholder={placeholder} onChange={(e) => setText(e.target.value)} />
        <Button type="submit" size="sm" variant="secondary" loading={save.isPending} disabled={text.trim() === value}>Save</Button>
      </div>
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </form>
  );
}

/** The three uploads the automatic Verified badge is scored on; the API's own wording does not say so. */
const BADGE_NOTE: Record<string, string> = {
  registration: "Required for the Verified badge",
  ntn: "Required for the Verified badge",
  cnic: "Front image required for the Verified badge",
};

function SectionCard({ section, status }: { section: VerificationSection; status: VerificationStatus }) {
  const id = `section-${section.key}`;
  return (
    <Card aria-labelledby={id}>
      <CardHeader titleId={id} title={section.title} description={section.description} />
      <CardContent className="space-y-4">
        <p className="text-xs font-medium text-muted">{BADGE_NOTE[section.key] ?? section.requirement} · PDF, JPG or PNG, up to 10 MB</p>
        {section.key === "ntn" && <DetailField field="ntn_number" label="Your NTN number" value={status.ntn_number ?? ""} placeholder="1234567-8" />}
        {section.key === "address" && <DetailField field="business_address" label="Your business address" value={status.business_address ?? ""} placeholder="Street and area" />}
        {section.items.map((item) => <UploadSlot key={item.doc_type} item={item} showLabel={section.items.length > 1} />)}
        {section.key === "income_tax" && (
          <DetailField field="income_tax_exception" label="Why no return applies" value={status.income_tax_exception ?? ""} placeholder="Leave empty if you have a return" hint="An administrator reads this when reviewing your business." />
        )}
      </CardContent>
    </Card>
  );
}

function History() {
  const q = useQuery({ queryKey: ["verification", "history"], queryFn: () => verificationApi.history() });
  if (!q.data?.items.length) return null;
  return (
    <Card aria-labelledby="history-title">
      <CardHeader titleId="history-title" title="Verification history" />
      <CardContent>
        <Table caption="Verification history" bordered={false} head={["When", "Document", "Event", "Note"]}>
          {q.data.items.slice(0, 20).map((e) => (
            <tr key={e.id}>
              <Td>{formatDateTime(e.created_at)}</Td>
              <Td>{humanize(e.doc_type)}</Td>
              <Td>{humanize(e.status)}</Td>
              <Td>{e.reason ?? "—"}</Td>
            </tr>
          ))}
        </Table>
      </CardContent>
    </Card>
  );
}

export default function VerificationPage() {
  const q = useQuery({
    queryKey: ["verification", "status"],
    queryFn: () => verificationApi.status(),
    refetchInterval: (query) =>
      query.state.data?.sections?.some((s) => s.items.some((i) => i.document && ["pending", "processing"].includes(i.document.verification_status))) ? 5000 : false,
  });
  const s = q.data;
  const qc = useQueryClient();
  const setup = useBusinessSetup();
  const stamp = s?.documents.map((d) => `${d.document_id}:${d.status}`).join();
  useEffect(() => {
    void qc.invalidateQueries({ queryKey: ["verification", "history"] });
  }, [stamp, qc]);
  return (
    <>
      <PageHeader
        title="Document verification"
        description="Your Trust and Verification Centre. Upload each document in its own section. Text is read with OCR and compared with your details. This is document-based checking and is not confirmed with FBR, SECP, NADRA or your bank."
      />
      {setup && <SetupProgress steps={setup} current="documents" />}
      {q.isPending ? (
        <div className="space-y-4">
          <KpiSkeleton count={1} />
          <TableSkeleton rows={3} columns={3} label="Loading documents" />
        </div>
      ) : q.isError || !s ? (
        <ErrorState title="Could not load verification status" error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <div className="space-y-4">
          <AssessmentSummary status={s} />
          {!!s.sections?.length && <CheckCards status={s} />}
          {s.sections?.length ? (
            <div className="grid gap-4 lg:grid-cols-2">
              {s.sections.map((section) => <SectionCard key={section.key} section={section} status={s} />)}
            </div>
          ) : (
            <p className="rounded-lg border border-border bg-surface px-4 py-3 text-sm text-ink">Create your business profile first, then upload your documents here.</p>
          )}
          <ScoreBreakdown status={s} />
          <RegistrationPanel />
          <MyVerificationReview />
          <History />
        </div>
      )}
    </>
  );
}
