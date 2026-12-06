"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { assistantApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { containsPrivateData } from "@/lib/privacy";
import { PageHeader } from "@/components/shared/misc";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface Turn {
  q: string;
  a?: string;
  disclaimer?: string;
  error?: string;
}

export default function AssistantPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const [warning, setWarning] = useState<string | null>(null);
  const ask = useMutation({
    mutationFn: (q: string) => assistantApi.ask(q),
    onSuccess: (res, q) => setTurns((t) => t.map((x) => (x.q === q && !x.a && !x.error ? { ...x, a: res.answer, disclaimer: res.disclaimer } : x))),
    onError: (e, q) => {
      const msg = e instanceof ApiError && (e.status === 503 || e.status === 504) ? "The assistant is unavailable right now. The rest of the platform keeps working. Please try again." : errorMessage(e);
      setTurns((t) => t.map((x) => (x.q === q && !x.a && !x.error ? { ...x, error: msg } : x)));
    },
  });
  const submit = (q: string) => {
    if (containsPrivateData(q)) {
      setWarning("Your question appears to contain a CNIC number. Remove it before sending; CNIC numbers are never sent to the assistant.");
      return;
    }
    setWarning(null);
    setTurns((t) => [...t, { q }]);
    setQuestion("");
    ask.mutate(q);
  };
  return (
    <>
      <PageHeader title="AI Assistant" description="Ask about investment concepts or how to use the platform." />
      <p role="note" className="mb-4 rounded-md border border-border bg-surface px-4 py-3 text-sm text-muted">
        Answers are informational and are not financial advice. CNIC numbers, uploaded documents and other users&apos; private data are never sent to the assistant provider.
      </p>
      <div className="space-y-4" aria-live="polite">
        {turns.map((t, i) => (
          <Card key={i}>
            <CardContent className="space-y-2">
              <p className="text-sm font-medium">{t.q}</p>
              {t.a ? (
                <>
                  <p className="whitespace-pre-wrap text-sm">{t.a}</p>
                  {t.disclaimer && <p className="text-xs text-muted">{t.disclaimer}</p>}
                </>
              ) : t.error ? (
                <div role="alert" className="flex flex-wrap items-center gap-3 text-sm text-danger">
                  {t.error}
                  <Button variant="secondary" size="sm" onClick={() => { setTurns((all) => all.filter((_, j) => j !== i)); submit(t.q); }}>Retry</Button>
                </div>
              ) : (
                <p className="text-sm text-muted" role="status">Waiting for answer...</p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
      <form
        className="mt-6 space-y-2"
        onSubmit={(e) => {
          e.preventDefault();
          const q = question.trim();
          if (q.length >= 3) submit(q);
        }}
      >
        <Textarea label="Your question" value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={1000} error={warning ?? undefined} />
        <Button type="submit" loading={ask.isPending} disabled={question.trim().length < 3}>Ask</Button>
      </form>
    </>
  );
}
