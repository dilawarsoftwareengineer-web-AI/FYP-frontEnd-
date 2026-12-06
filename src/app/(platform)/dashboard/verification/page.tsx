"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { verificationApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { DocType, VerificationDocument } from "@/lib/api/types";
import { PageHeader, Stat, StatusBadge, VerificationBadge } from "@/components/shared/misc";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatDateTime, formatRatio, NOT_AVAILABLE } from "@/lib/utils";
import { checkFile } from "@/lib/validation";

const DOCS: { type: DocType; label: string; help: string }[] = [
  { type: "registration", label: "Business registration certificate", help: "SECP or registrar certificate showing the business name." },
  { type: "tax", label: "Tax certificate (NTN)", help: "FBR NTN certificate in the business or owner name." },
  { type: "cnic", label: "Owner CNIC", help: "Front side, clearly readable." },
];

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
  return (
    <li className="flex flex-col gap-3 py-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="min-w-0">
        <p className="font-medium">{spec.label}</p>
        <p className="text-xs text-muted">{spec.help}</p>
        {doc ? (
          <div className="mt-2 space-y-1 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={doc.status} />
              <span className="text-xs text-muted">Uploaded {formatDateTime(doc.uploaded_at)}</span>
            </div>
            <p className="tabular text-xs text-muted">
              Text similarity: {formatRatio(doc.similarity)} · Rules passed: {doc.rules_passed ?? NOT_AVAILABLE}
              {doc.rules_total ? ` of ${doc.rules_total}` : ""}
            </p>
            {doc.message && <p className="text-xs">{doc.message}</p>}
            {doc.checks && doc.checks.length > 0 && (
              <ul className="mt-1 space-y-0.5 text-xs">
                {doc.checks.map((c) => (
                  <li key={c.name} className={c.passed ? "text-success" : "text-danger"}>
                    {c.passed ? "Passed" : "Failed"}: {c.name}
                    {c.detail ? ` (${c.detail})` : ""}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <p className="mt-2 text-xs text-muted">Not uploaded</p>
        )}
        {err && <p role="alert" className="mt-1 text-sm text-danger">{err}</p>}
      </div>
      <div>
        <input
          ref={input}
          type="file"
          accept=".pdf,.jpg,.jpeg,.png"
          className="sr-only"
          aria-label={`Choose file for ${spec.label}`}
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (!f) return;
            const problem = checkFile(f);
            setErr(problem);
            if (!problem) upload.mutate(f);
          }}
        />
        <Button variant={doc ? "secondary" : "primary"} size="sm" loading={upload.isPending} onClick={() => input.current?.click()}>
          {doc ? "Replace document" : "Upload document"}
        </Button>
      </div>
    </li>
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
        title="Document Verification"
        description="Upload three documents. Text is extracted with OCR and compared with your profile. Verification is document-based and is not confirmed with SECP or FBR."
      />
      <QueryState query={q}>
        {(s) => (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <Stat label="Trust Score" value={s.trust_score ?? NOT_AVAILABLE} hint="0 to 100, from OCR similarity and validation rules" />
              <Stat label="Badge" value={<VerificationBadge badge={s.badge} />} />
            </div>
            <Card>
              <CardHeader title="Required documents" description="PDF, JPG or PNG, up to 10 MB each. Files are encrypted at rest." />
              <CardContent className="py-0">
                <ul className="divide-y divide-border">
                  {DOCS.map((spec) => (
                    <DocRow
                      key={spec.type}
                      spec={spec}
                      doc={[...s.documents].filter((d) => d.doc_type === spec.type).sort((a, b) => b.uploaded_at.localeCompare(a.uploaded_at))[0]}
                    />
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        )}
      </QueryState>
    </>
  );
}
