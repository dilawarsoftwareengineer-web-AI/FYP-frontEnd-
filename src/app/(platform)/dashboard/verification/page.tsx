"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { verificationApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { DocType, VerificationDocument, VerificationStatus } from "@/lib/api/types";
import { PageHeader, StatusBadge, VerificationBadge } from "@/components/shared/misc";
import { ErrorState, KpiSkeleton, TableSkeleton } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatDateTime, formatRatio, NOT_AVAILABLE } from "@/lib/utils";
import { checkFile } from "@/lib/validation";

const DOCS: { type: DocType; label: string; help: string }[] = [
  { type: "registration", label: "Business registration certificate", help: "SECP or registrar certificate showing the business name." },
  { type: "tax", label: "Tax certificate (NTN)", help: "FBR NTN certificate in the business or owner name." },
  { type: "cnic", label: "Owner CNIC", help: "Front side, clearly readable." },
];

const latest = (s: VerificationStatus, type: DocType) =>
  [...s.documents].filter((d) => d.doc_type === type).sort((a, b) => b.uploaded_at.localeCompare(a.uploaded_at))[0];

function DocRow({ spec, doc }: { spec: (typeof DOCS)[number]; doc?: VerificationDocument }) {
  const qc = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const [err, setErr] = useState<string | null>(null);
  const upload = useMutation({
    mutationFn: (f: File) => verificationApi.upload(spec.type, f),
    onSuccess: () => {
      toast.success(`${spec.label} uploaded. Processing has started.`);
      qc.invalidateQueries({ queryKey: ["verification"] });
    },
    onError: (e) => {
      const msg = e instanceof ApiError && e.status === 413 ? "File is too large." : e instanceof ApiError && e.status === 415 ? "Unsupported file type." : errorMessage(e);
      setErr(msg);
      toast.error(msg);
    },
  });
  const failed = doc?.checks?.filter((c) => !c.passed) ?? [];
  const rejected = doc && (doc.status === "rejected" || doc.status === "unreadable" || doc.status === "failed");
  const errId = `doc-${spec.type}-error`;
  return (
    <li className="grid gap-3 px-4 py-4 sm:px-5 md:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto] md:items-start md:gap-4">
      <div className="min-w-0">
        <p className="font-medium text-ink">{spec.label}</p>
        <p className="text-xs text-muted">{spec.help}</p>
        {doc?.original_filename && <p className="mt-1 truncate text-xs text-muted">File: {doc.original_filename}</p>}
      </div>
      <div className="flex flex-wrap items-center gap-2 md:flex-col md:items-start md:gap-1">
        <span className="text-xs text-muted md:hidden">Status</span>
        {doc ? <StatusBadge status={doc.status} /> : <StatusBadge status="draft" label="Not submitted" />}
        {doc && <span className="text-xs text-muted">Uploaded {formatDateTime(doc.uploaded_at)}</span>}
      </div>
      <dl className="tabular grid grid-cols-2 gap-x-4 text-sm md:grid-cols-1">
        <div>
          <dt className="text-xs text-muted">OCR similarity</dt>
          <dd className="text-ink">{doc ? formatRatio(doc.similarity) : "–"}</dd>
        </div>
        <div className="md:mt-1">
          <dt className="text-xs text-muted">Rules passed</dt>
          <dd className="text-ink">
            {doc ? (doc.rules_passed ?? NOT_AVAILABLE) : "–"}
            {doc?.rules_total ? ` of ${doc.rules_total}` : ""}
          </dd>
        </div>
      </dl>
      <div className="md:text-right">
        <input
          ref={input}
          type="file"
          accept=".pdf,.jpg,.jpeg,.png"
          className="sr-only"
          tabIndex={-1}
          aria-label={`Choose file for ${spec.label}`}
          aria-describedby={err ? errId : undefined}
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (!f) return;
            const problem = checkFile(f);
            setErr(problem);
            if (!problem) upload.mutate(f);
          }}
        />
        <Button
          variant={doc ? "secondary" : "primary"}
          size="sm"
          loading={upload.isPending}
          loadingLabel="Uploading"
          aria-label={`${doc ? (rejected ? "Re-upload" : "Replace") : "Upload"} ${spec.label}`}
          onClick={() => input.current?.click()}
        >
          {doc ? (rejected ? "Re-upload" : "Replace") : "Upload"}
        </Button>
      </div>
      {(doc?.message || failed.length > 0 || err || (doc?.checks?.length ?? 0) > 0) && (
        <div className="space-y-1 text-sm md:col-span-4">
          {doc?.message && <p className={rejected ? "text-danger" : "text-ink-2"}>{rejected ? "Reason: " : ""}{doc.message}</p>}
          {doc?.checks && doc.checks.length > 0 && (
            <details className="group">
              <summary className="cursor-pointer text-xs text-muted hover:text-ink">
                Validation checks ({doc.checks.length - failed.length} of {doc.checks.length} passed)
              </summary>
              <ul className="mt-1 space-y-0.5 text-xs">
                {doc.checks.map((c) => (
                  <li key={c.name} className={c.passed ? "text-success" : "text-danger"}>
                    {c.passed ? "Passed" : "Failed"}: {c.name}
                    {c.detail ? ` (${c.detail})` : ""}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {err && <p id={errId} role="alert" className="text-danger">{err}</p>}
        </div>
      )}
    </li>
  );
}

function TrustSummary({ s }: { s: VerificationStatus }) {
  const processed = DOCS.filter((d) => latest(s, d.type)?.status === "processed").length;
  const score = s.trust_score;
  return (
    <div className="rounded-lg border border-border bg-surface p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <p className="text-sm text-ink">
          Trust score{" "}
          <span className="tabular text-md font-semibold">{score ?? NOT_AVAILABLE}</span>
          {score != null && <span className="text-muted"> / 100</span>}
        </p>
        <span className="text-sm text-muted" aria-hidden>·</span>
        <p className="tabular text-sm text-muted">{processed} of {DOCS.length} required documents read successfully</p>
        <VerificationBadge badge={s.badge} />
      </div>
      {score != null && (
        <div
          className="mt-3 h-1.5 w-full max-w-md overflow-hidden rounded-full bg-sunken"
          role="progressbar"
          aria-label="Trust score"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={score}
        >
          <div className="h-full rounded-full bg-primary" style={{ width: `${Math.max(0, Math.min(100, score))}%` }} />
        </div>
      )}
    </div>
  );
}

export default function VerificationPage() {
  const q = useQuery({
    queryKey: ["verification", "status"],
    queryFn: () => verificationApi.status(),
    refetchInterval: (query) =>
      query.state.data?.documents.some((d) => d.status === "processing" || d.status === "uploaded") ? 5000 : false,
  });
  return (
    <>
      <PageHeader
        title="Document verification"
        description="Upload three documents. Text is extracted with OCR and compared with your profile. Verification is document-based and is not confirmed with SECP or FBR."
      />
      {q.isPending ? (
        <div className="space-y-4">
          <KpiSkeleton count={1} />
          <TableSkeleton rows={3} columns={4} label="Loading documents" />
        </div>
      ) : q.isError ? (
        <ErrorState title="Could not load verification status" error={q.error} onRetry={() => q.refetch()} />
      ) : (
        <div className="space-y-4">
          <TrustSummary s={q.data} />
          {q.data.under_review && (
            <p role="status" className="rounded-lg border border-border bg-sunken px-4 py-3 text-sm text-ink">
              Your documents are waiting for an administrator to review them. The badge stays Pending until then.
            </p>
          )}
          <div className="grid gap-4 xl:grid-cols-12">
            <Card className="xl:col-span-8" aria-labelledby="docs-title">
              <CardHeader titleId="docs-title" title="Required documents" description="PDF, JPG or PNG, up to 10 MB each. Files are encrypted at rest." />
              <div className="hidden border-y border-border bg-sunken px-5 py-2 text-xs font-medium text-muted md:grid md:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto] md:gap-4" aria-hidden>
                <span>Document</span>
                <span>Status</span>
                <span>OCR result</span>
                <span className="text-right">Actions</span>
              </div>
              <ul className="divide-y divide-border" aria-label="Required documents">
                {DOCS.map((spec) => (
                  <DocRow key={spec.type} spec={spec} doc={latest(q.data, spec.type)} />
                ))}
              </ul>
            </Card>
            <Card className="xl:col-span-4" aria-labelledby="trust-how">
              <CardHeader titleId="trust-how" title="How the trust score is calculated" />
              <CardContent className="space-y-3 text-sm text-ink-2">
                <p>The score runs from 0 to 100 and is computed from each uploaded document:</p>
                <ul className="list-disc space-y-1 pl-5">
                  <li><span className="font-medium text-ink">OCR similarity</span>: how closely the extracted text matches your business profile (name, owner CNIC).</li>
                  <li><span className="font-medium text-ink">Validation rules</span>: format and consistency checks on each document.</li>
                </ul>
                <p>Missing or rejected documents lower the score. Your verification badge follows from the score. If something in the documents does not match, an administrator reviews them before the badge is given.</p>
                <p className="text-xs text-muted">Processing usually finishes within a minute; this page refreshes automatically while a document is being processed.</p>
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </>
  );
}
