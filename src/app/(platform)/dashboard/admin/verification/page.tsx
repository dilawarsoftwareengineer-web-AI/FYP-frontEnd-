"use client";

import Link from "next/link";
import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { adminApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { BusinessProfile } from "@/lib/api/types";
import { PageHeader, Pagination, ReasonDialog, StatusBadge, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { EmptyState, QueryState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { formatDateTime, humanize, NOT_AVAILABLE } from "@/lib/utils";

const SIZE = 10;

function Evidence({ businessId }: { businessId: number }) {
  const q = useQuery({ queryKey: ["admin", "evidence", businessId], queryFn: () => adminApi.verificationEvidence(businessId) });
  return (
    <QueryState query={q} loadingRows={1} isEmpty={(d) => d.documents.length === 0} empty={<p className="text-sm text-muted">No documents uploaded.</p>}>
      {(d) => (
        <table className="tabular w-full text-left text-sm">
          <thead className="text-xs text-muted"><tr><th className="py-1">Document</th><th>Status</th><th>Uploaded</th><th>Message</th></tr></thead>
          <tbody>
            {d.documents.map((doc) => (
              <tr key={doc.document_id} className="border-t border-border">
                <td className="py-1.5">{humanize(doc.doc_type)}</td>
                <td><StatusBadge status={doc.status} /></td>
                <td>{formatDateTime(doc.uploaded_at)}</td>
                <td className="text-muted">{doc.message ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </QueryState>
  );
}

export default function AdminVerificationPage() {
  const qc = useQueryClient();
  const [badge, setBadge] = useState("pending");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<number | null>(null);
  const [action, setAction] = useState<{ b: BusinessProfile; decision: "approve" | "reject" } | null>(null);
  const q = useQuery({
    queryKey: ["admin", "verifications", badge, page],
    queryFn: () => adminApi.verifications({ badge: badge || undefined, page, size: SIZE }),
    placeholderData: keepPreviousData,
  });
  const override = useMutation({
    mutationFn: ({ b, decision, reason }: { b: BusinessProfile; decision: "approve" | "reject"; reason: string }) => adminApi.override(b.business_id, decision, reason),
    onSuccess: (r) => {
      toast.success(`Decision recorded. Badge: ${humanize(r.badge)}.`);
      setAction(null);
      qc.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <>
      <PageHeader
        title="Document Verification"
        description="Review OCR results and approve or reject verification. Every decision requires a reason and is audited (FR-12.2)."
        actions={
          <div className="w-48">
            <Select
              aria-label="Badge"
              placeholder="All"
              options={[{ value: "pending", label: "Pending" }, { value: "not_verified", label: "Not verified" }, { value: "verified", label: "Verified" }]}
              value={badge}
              onChange={(e) => { setBadge(e.target.value); setPage(1); }}
            />
          </div>
        }
      />
      <QueryState query={q} isEmpty={(d) => d.items.length === 0} empty={<EmptyState title="No businesses in this queue" />}>
        {(d) => (
          <>
            <ul className="space-y-3">
              {d.items.map((b) => (
                <li key={b.business_id}>
                  <Card>
                    <CardContent className="space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <Link href={`/dashboard/businesses/${b.business_id}`} className="font-semibold hover:text-primary">{b.name}</Link>
                          <p className="tabular text-sm text-muted">{b.sector} · Trust Score {b.trust_score ?? NOT_AVAILABLE} · Updated {formatDateTime(b.updated_at)}</p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          <VerificationBadge badge={b.badge} />
                          <TierBadge tier={b.tier} />
                          <Button size="sm" variant="secondary" aria-expanded={open === b.business_id} onClick={() => setOpen(open === b.business_id ? null : b.business_id)}>
                            {open === b.business_id ? "Hide documents" : "View documents"}
                          </Button>
                          <Button size="sm" onClick={() => setAction({ b, decision: "approve" })}>Approve</Button>
                          <Button size="sm" variant="danger" onClick={() => setAction({ b, decision: "reject" })}>Reject</Button>
                        </div>
                      </div>
                      {open === b.business_id && <Evidence businessId={b.business_id} />}
                    </CardContent>
                  </Card>
                </li>
              ))}
            </ul>
            <Pagination page={d.page} size={d.size} total={d.total} onPage={setPage} />
          </>
        )}
      </QueryState>
      <ReasonDialog
        open={!!action}
        title={action ? `${action.decision === "approve" ? "Approve" : "Reject"} verification for ${action.b.name}` : ""}
        confirmLabel={action?.decision === "approve" ? "Approve verification" : "Reject verification"}
        destructive={action?.decision === "reject"}
        loading={override.isPending}
        onClose={() => setAction(null)}
        onConfirm={(reason) => action && override.mutate({ ...action, reason })}
      />
    </>
  );
}
