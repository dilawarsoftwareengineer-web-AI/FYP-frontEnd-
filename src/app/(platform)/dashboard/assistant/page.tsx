"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { Markdown } from "@astryxdesign/core/Markdown";
import { toast } from "sonner";
import { assistantApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { AssistantMessage } from "@/lib/api/types";
import { containsPrivateData } from "@/lib/privacy";
import { useAuth } from "@/providers/auth-provider";
import { PageHeader } from "@/components/shared/misc";
import { EmptyState, ErrorState, InlineAlert, LoadingBlock } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { cn, formatDateTime } from "@/lib/utils";

const EXAMPLES: Record<string, string[]> = {
  business: ["What is my Trust Score and why?", "How can I move up a tier?", "Explain my funding prediction", "What is my runway?"],
  investor: ["Which businesses match my preferences?", "How is the Trust Score calculated?", "What do the tiers mean?"],
  admin: ["How many items are waiting for review?", "How are tiers calculated?"],
};

// Replies are model output: never fetch a remote image they name, just show its description.
const ReplyImage = ({ alt }: { alt: string }) => <span>{alt}</span>;

export default function AssistantPage() {
  const qc = useQueryClient();
  const { user } = useAuth();
  const [activeId, setActiveId] = useState<number | null>(null);
  const [question, setQuestion] = useState("");
  const [warning, setWarning] = useState<string | null>(null);
  const [toDelete, setToDelete] = useState<{ id: number; title: string } | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  const list = useQuery({ queryKey: ["assistant", "conversations"], queryFn: assistantApi.conversations });
  const thread = useQuery({
    queryKey: ["assistant", "messages", activeId],
    queryFn: () => assistantApi.messages(activeId as number),
    enabled: activeId != null,
    // poll only while a reply is being written
    refetchInterval: (query) => (query.state.data?.items.some((m) => m.status === "pending") ? 1000 : false),
  });
  const messages: AssistantMessage[] = activeId == null ? [] : thread.data?.items ?? [];
  const waiting = messages.some((m) => m.status === "pending");

  const refresh = (id: number) => {
    qc.invalidateQueries({ queryKey: ["assistant", "conversations"] });
    qc.invalidateQueries({ queryKey: ["assistant", "messages", id] });
  };
  const send = useMutation({
    mutationFn: async (q: string) => {
      const id = activeId ?? (await assistantApi.create()).id;
      setActiveId(id);
      await assistantApi.send(id, q);
      return id;
    },
    onSuccess: (id) => {
      setQuestion("");
      refresh(id);
    },
    onError: (e) => {
      toast.error(errorMessage(e));
      if (activeId != null) refresh(activeId);
    },
  });
  const retry = useMutation({
    mutationFn: (messageId: number) => assistantApi.retry(messageId),
    onSuccess: () => activeId != null && refresh(activeId),
    onError: (e) => toast.error(errorMessage(e)),
  });
  const stop = useMutation({
    mutationFn: (messageId: number) => assistantApi.stop(messageId),
    onSuccess: () => activeId != null && refresh(activeId),
    onError: (e) => toast.error(errorMessage(e)),
  });
  const remove = useMutation({
    mutationFn: (id: number) => assistantApi.remove(id),
    onSuccess: (_, id) => {
      if (id === activeId) setActiveId(null);
      qc.invalidateQueries({ queryKey: ["assistant", "conversations"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const submit = (text: string) => {
    const q = text.trim();
    if (q.length < 3 || send.isPending || waiting) return;
    if (containsPrivateData(q)) {
      setWarning("Your question appears to contain a CNIC number. Remove it before sending; CNIC numbers are never sent to the assistant.");
      return;
    }
    setWarning(null);
    send.mutate(q);
  };

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [messages.length, waiting]);

  return (
    <>
      <PageHeader title="AI Assistant" description="Ask about your scores, ranking, predictions, matches or how to use Venture Bridge." />
      <div className="grid gap-4 lg:grid-cols-[16rem_1fr]">
        <aside className="rounded-lg border border-border bg-surface p-3" aria-label="Conversations">
          <Button variant="secondary" size="sm" className="w-full" icon={<Plus className="size-4" aria-hidden />} onClick={() => setActiveId(null)}>
            New conversation
          </Button>
          {list.isError ? (
            <p className="mt-3 text-sm text-danger" role="alert">{errorMessage(list.error)}</p>
          ) : (
            <ul className="mt-3 max-h-40 space-y-1 overflow-y-auto lg:max-h-[calc(100dvh-19rem)]">
              {list.data?.items.map((c) => (
                <li key={c.id} className="group flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => setActiveId(c.id)}
                    aria-current={c.id === activeId || undefined}
                    className={cn("min-h-10 min-w-0 flex-1 rounded-md px-2 py-1 text-left text-sm hover:bg-hover", c.id === activeId && "bg-primary-subtle")}
                  >
                    <span className="block truncate text-ink">{c.title}</span>
                    <span className="block text-xs text-muted">{formatDateTime(c.updated_at)}</span>
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete conversation ${c.title}`}
                    onClick={() => setToDelete({ id: c.id, title: c.title })}
                    className="rounded-md p-2 text-muted hover:bg-hover hover:text-danger"
                  >
                    <Trash2 className="size-4" aria-hidden />
                  </button>
                </li>
              ))}
              {list.data?.items.length === 0 && <li className="px-2 py-1 text-sm text-muted">No conversations yet.</li>}
            </ul>
          )}
        </aside>

        <div className="flex h-[calc(100dvh-13rem)] min-h-[420px] flex-col overflow-hidden rounded-lg border border-border bg-surface">
          <div className="flex-1 overflow-y-auto px-4 py-5 sm:px-6" aria-live="polite" aria-relevant="additions text">
            {activeId != null && thread.isPending ? (
              <LoadingBlock rows={3} label="Loading conversation" />
            ) : activeId != null && thread.isError ? (
              <ErrorState title="Could not load this conversation" error={thread.error} onRetry={() => thread.refetch()} />
            ) : messages.length === 0 ? (
              <EmptyState
                bordered={false}
                icon={MessageSquare}
                title="Ask a question"
                description="The assistant only sees data you are allowed to see."
                action={
                  <div className="flex flex-wrap justify-center gap-2">
                    {(EXAMPLES[user?.role ?? "business"] ?? []).map((e) => (
                      <Button key={e} variant="secondary" size="sm" onClick={() => submit(e)}>{e}</Button>
                    ))}
                  </div>
                }
              />
            ) : (
              <ol className="space-y-4">
                {messages.map((m, i) =>
                  m.role === "user" ? (
                    <li key={m.id} className="flex flex-col items-end">
                      <p className="max-w-[85%] whitespace-pre-wrap break-words rounded-lg rounded-br-sm bg-primary px-3 py-2 text-sm text-on-primary sm:max-w-[70%]">
                        <span className="sr-only">You asked: </span>
                        {m.content}
                      </p>
                      <time className="mt-1 text-xs text-muted">{formatDateTime(m.created_at)}</time>
                    </li>
                  ) : (
                    <li key={m.id} className="flex flex-col items-start">
                      <div className="max-w-[85%] rounded-lg rounded-bl-sm bg-hover px-3 py-2 text-sm text-ink sm:max-w-[70%]">
                        <span className="sr-only">Assistant: </span>
                        {m.status === "pending" ? (
                          <>
                            {m.content && (
                              <div className="wrap-anywhere">
                                <Markdown density="compact" headingLevelStart={3} components={{ image: ReplyImage }}>{m.content}</Markdown>
                              </div>
                            )}
                            <p className="text-muted" role="status">{m.content ? "Still writing..." : "Writing a reply. A local model can take up to a minute..."}</p>
                            <Button className="mt-2" variant="secondary" size="sm" loading={stop.isPending} onClick={() => stop.mutate(m.id)}>Stop</Button>
                          </>
                        ) : m.status === "failed" ? (
                          <>
                            {m.content && (
                              <div className="wrap-anywhere">
                                <Markdown density="compact" headingLevelStart={3} components={{ image: ReplyImage }}>{m.content}</Markdown>
                              </div>
                            )}
                            <p className="text-danger" role="alert">{m.notice}</p>
                          </>
                        ) : (
                          <>
                            <div className="wrap-anywhere">
                              <Markdown density="compact" headingLevelStart={3} components={{ image: ReplyImage }}>{m.content}</Markdown>
                            </div>
                            {m.notice && <p className="mt-2 text-xs text-warning">{m.notice}</p>}
                            {m.source === "records" && <p className="mt-2 text-xs text-muted">Answered from your records, without the language model.</p>}
                            {m.data_used.length > 0 && <p className="mt-2 text-xs text-muted">Based on: {m.data_used.join(", ")}</p>}
                          </>
                        )}
                        {i === messages.length - 1 && m.status !== "pending" && (m.status === "failed" || m.source === "platform") && (
                          <Button className="mt-2" variant="secondary" size="sm" loading={retry.isPending} onClick={() => retry.mutate(m.id)}>Retry</Button>
                        )}
                      </div>
                      <time className="mt-1 text-xs text-muted">{formatDateTime(m.completed_at ?? m.created_at)}</time>
                    </li>
                  ),
                )}
              </ol>
            )}
            <div ref={bottom} />
          </div>
          <form
            className="border-t border-border p-3"
            onSubmit={(e) => {
              e.preventDefault();
              submit(question);
            }}
          >
            {warning && (
              <InlineAlert tone="warning" className="mb-2" role="alert">{warning}</InlineAlert>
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
                    submit(question);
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
              <Button type="submit" loading={send.isPending || waiting} loadingLabel="Waiting" disabled={question.trim().length < 3}>Send</Button>
            </div>
            <p id="assistant-note" className="mt-2 text-xs text-muted">
              AI-generated guidance, not financial advice. Predictions are estimates. CNIC numbers, uploaded documents and other users&apos; private data are never sent to the assistant. Conversations are saved encrypted until you delete them.
            </p>
          </form>
        </div>
      </div>
      <Dialog
        open={!!toDelete}
        onClose={() => setToDelete(null)}
        title="Delete this conversation?"
        description={toDelete ? `"${toDelete.title}" will be deleted. This cannot be undone.` : undefined}
        footer={
          <>
            <Button variant="secondary" data-autofocus onClick={() => setToDelete(null)}>Cancel</Button>
            <Button
              variant="destructive"
              onClick={() => {
                if (toDelete) remove.mutate(toDelete.id);
                setToDelete(null);
              }}
            >
              Delete conversation
            </Button>
          </>
        }
      >
        {null}
      </Dialog>
    </>
  );
}
