"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Flag } from "lucide-react";
import { toast } from "sonner";
import { engagementApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { InlineAlert } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";

/** Reports a published review to administrators (POST /api/reviews/{id}/report). */
export function ReportReviewButton({ reviewId }: { reviewId: number }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const close = () => { setOpen(false); setReason(""); setErr(null); };
  const m = useMutation({
    mutationFn: () => engagementApi.reportReview(reviewId, reason.trim()),
    onSuccess: () => { toast.success("Report sent to the moderation team."); close(); },
    onError: (e) =>
      setErr(e instanceof ApiError && e.code === "duplicate_report" ? "You already have an open report for this review." : errorMessage(e)),
  });
  return (
    <>
      <Button size="sm" variant="ghost" icon={<Flag className="size-4" aria-hidden />} onClick={() => setOpen(true)} aria-label={`Report review ${reviewId}`}>
        Report
      </Button>
      <Dialog
        open={open}
        onClose={close}
        size="form"
        title="Report this review"
        description="An administrator will check the review against the content guidelines."
        footer={
          <>
            <Button variant="secondary" onClick={close}>Cancel</Button>
            <Button
              variant="danger"
              loading={m.isPending}
              onClick={() => {
                if (reason.trim().length < 10) return setErr("Describe the problem in at least 10 characters.");
                setErr(null);
                m.mutate();
              }}
            >
              Send report
            </Button>
          </>
        }
      >
        <Textarea label="Reason" value={reason} onChange={(e) => setReason(e.target.value)} maxLength={2000} />
        {err && <InlineAlert className="mt-3">{err}</InlineAlert>}
      </Dialog>
    </>
  );
}
