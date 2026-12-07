"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { MessageSquare } from "lucide-react";
import { assistantApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { containsPrivateData } from "@/lib/privacy";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, InlineAlert } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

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
  const bottom = useRef<HTMLDivElement>(null);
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

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [turns]);

  const canSend = question.trim().length >= 3 && !ask.isPending;

  return (
    <>
      <PageHeader title="AI Assistant" description="Ask about investment concepts or how to use the platform." />
      <div className="flex h-[calc(100dvh-13rem)] min-h-[420px] flex-col overflow-hidden rounded-lg border border-border bg-surface">
        <div className="flex-1 overflow-y-auto px-4 py-5 sm:px-6" aria-live="polite" aria-relevant="additions text">
          {turns.length === 0 ? (
            <EmptyState
              bordered={false}
              icon={MessageSquare}
              title="Ask a question"
              description="For example: How is the Trust Score calculated? What does Tier B mean?"
            />
          ) : (
            <ol className="space-y-4">
              {turns.map((t, i) => (
                <li key={i} className="space-y-3">
                  <div className="flex justify-end">
                    <p className="max-w-[85%] whitespace-pre-wrap break-words rounded-lg rounded-br-sm bg-primary px-3 py-2 text-sm text-white sm:max-w-[70%]">
                      <span className="sr-only">You asked: </span>
                      {t.q}
                    </p>
                  </div>
                  <div className="flex justify-start">
                    <div className="max-w-[85%] rounded-lg rounded-bl-sm bg-hover px-3 py-2 text-sm text-ink sm:max-w-[70%]">
                      <span className="sr-only">Assistant: </span>
                      {t.a ? (
                        <>
                          <p className="whitespace-pre-wrap break-words">{t.a}</p>
                          {t.disclaimer && <p className="mt-2 text-xs text-muted">{t.disclaimer}</p>}
                        </>
                      ) : t.error ? (
                        <div role="alert" className="space-y-2">
                          <p className="text-danger">{t.error}</p>
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => {
                              setTurns((all) => all.filter((_, j) => j !== i));
                              submit(t.q);
                            }}
                          >
                            Retry
                          </Button>
                        </div>
                      ) : (
                        <p className="text-muted" role="status">Waiting for answer...</p>
                      )}
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          )}
          <div ref={bottom} />
        </div>
        <form
          className="border-t border-border p-3"
          onSubmit={(e) => {
            e.preventDefault();
            const q = question.trim();
            if (q.length >= 3) submit(q);
          }}
        >
          {warning && (
            <InlineAlert tone="warning" className="mb-2" role="alert">
              {warning}
            </InlineAlert>
          )}
          <div className="flex items-end gap-2">
            <label htmlFor="assistant-q" className="sr-only">Your question</label>
            <textarea
              id="assistant-q"
              rows={1}
              value={question}
              maxLength={1000}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  (e.currentTarget.form as HTMLFormElement | null)?.requestSubmit();
                }
              }}
              aria-invalid={!!warning || undefined}
              aria-describedby="assistant-note"
              placeholder="Ask a question"
              className={cn(
                "max-h-32 min-h-10 flex-1 resize-none rounded-md border bg-surface px-3 py-2 text-sm text-ink placeholder:text-faint focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15",
                warning ? "border-danger" : "border-border-strong",
              )}
            />
            <Button type="submit" loading={ask.isPending} loadingLabel="Asking" disabled={!canSend}>Ask</Button>
          </div>
          <p id="assistant-note" className="mt-2 text-xs text-muted">
            Answers are informational and are not financial advice. CNIC numbers, uploaded documents and other users&apos; private data are never sent to the assistant provider. Enter sends, Shift+Enter adds a line.
          </p>
        </form>
      </div>
    </>
  );
}
