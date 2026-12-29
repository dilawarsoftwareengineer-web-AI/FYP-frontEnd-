"use client";

import { useState } from "react";
import { REASON_CODES, type Decision } from "@/lib/api/verification";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";

export interface DecisionValues {
  reason_code: string;
  reason: string;
  internal_note?: string;
}

/** A decision needs a reason code and a note. The note reaches the business; the internal note never does. */
export function DecisionDialog({ decision, title, confirmLabel, loading, internal = true, onClose, onConfirm }: {
  decision: Decision | null;
  title: string;
  confirmLabel: string;
  loading?: boolean;
  internal?: boolean;
  onClose: () => void;
  onConfirm: (values: DecisionValues) => void;
}) {
  const [code, setCode] = useState("");
  const [note, setNote] = useState("");
  const [privateNote, setPrivateNote] = useState("");
  const [touched, setTouched] = useState(false);
  const close = () => {
    setCode("");
    setNote("");
    setPrivateNote("");
    setTouched(false);
    onClose();
  };
  if (!decision) return null;
  return (
    <Dialog
      open
      size="form"
      onClose={close}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={close}>Cancel</Button>
          <Button
            variant={decision === "reject" ? "destructive" : "primary"}
            loading={loading}
            onClick={() => {
              setTouched(true);
              if (code && note.trim().length >= 5) onConfirm({ reason_code: code, reason: note.trim(), internal_note: privateNote.trim() || undefined });
            }}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="space-y-3">
        <Select
          label="Reason code"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Choose a reason"
          error={touched && !code ? "Choose a reason." : undefined}
          options={Object.entries(REASON_CODES[decision]).map(([value, label]) => ({ value, label }))}
        />
        <Textarea
          label={decision === "escalate" ? "Why it needs another look (reviewers only)" : "Note to the business"}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          error={touched && note.trim().length < 5 ? "Write at least 5 characters." : undefined}
        />
        {internal && decision !== "escalate" && <Textarea label="Internal note (reviewers only, optional)" value={privateNote} onChange={(e) => setPrivateNote(e.target.value)} />}
      </div>
    </Dialog>
  );
}
