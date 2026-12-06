"use client";

import Link from "next/link";
import { use, useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Lock } from "lucide-react";
import { toast } from "sonner";
import { messagingApi, toPage } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { Message } from "@/lib/api/types";
import { ChatSocket, type SocketState } from "@/lib/ws/chat-socket";
import { mergeMessages, messageText } from "@/lib/messages";
import { useAuth } from "@/providers/auth-provider";
import { QueryState, EmptyState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { cn, formatDateTime } from "@/lib/utils";

const STATE_LABEL: Record<SocketState, string> = {
  connecting: "Connecting",
  open: "Live",
  reconnecting: "Reconnecting",
  closed: "Disconnected",
  forbidden: "Not allowed",
};

export default function ConversationPage({ params }: { params: Promise<{ conversationId: string }> }) {
  const { conversationId } = use(params);
  const { user } = useAuth();
  const qc = useQueryClient();
  const key = ["messages", conversationId];
  const q = useQuery({ queryKey: key, queryFn: async () => toPage(await messagingApi.messages(conversationId), 1, 200).items });
  const [state, setState] = useState<SocketState>("connecting");
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const socketRef = useRef<ChatSocket | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const s = new ChatSocket({
      convId: conversationId,
      onState: setState,
      onError: (msg) => toast.error(msg),
      onMessage: (m) => {
        qc.setQueryData<Message[]>(["messages", conversationId], (cur) => mergeMessages(cur ?? [], [m]));
        qc.invalidateQueries({ queryKey: ["conversations"] });
      },
    });
    socketRef.current = s;
    s.connect();
    messagingApi.markRead(conversationId).catch(() => undefined);
    return () => s.close();
  }, [conversationId, qc]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [q.data?.length]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const body = draft.trim();
    if (!body) return;
    setSending(true);
    try {
      const viaSocket = socketRef.current?.send(body) ?? false;
      if (!viaSocket) {
        const m = await messagingApi.send(conversationId, body);
        qc.setQueryData<Message[]>(key, (cur) => mergeMessages(cur ?? [], [m]));
      }
      setDraft("");
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-8rem)] min-h-[420px] flex-col rounded-lg border border-border bg-surface">
      <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
        <div className="flex items-center gap-2">
          <Link href="/dashboard/messages" aria-label="Back to conversations" className="rounded p-1 hover:bg-page">
            <ArrowLeft className="h-4 w-4" aria-hidden />
          </Link>
          <h1 className="font-semibold">Conversation</h1>
        </div>
        <span className="flex items-center gap-2 text-xs text-muted" role="status" aria-live="polite">
          <span className={cn("h-2 w-2 rounded-full", state === "open" ? "bg-success" : state === "forbidden" ? "bg-danger" : "bg-warning")} aria-hidden />
          {STATE_LABEL[state]}
          <Lock className="ml-2 h-3.5 w-3.5" aria-hidden /> Encrypted at rest
        </span>
      </div>
      <div className="flex-1 overflow-y-auto px-4 py-4" aria-live="polite">
        <QueryState query={q} isEmpty={(d) => d.length === 0} empty={<EmptyState title="No messages yet" description="Send the first message." />}>
          {(msgs) => (
            <ol className="space-y-3">
              {msgs.map((m) => {
                const mine = m.sender_id === user?.user_id;
                return (
                  <li key={m.msg_id} className={cn("flex", mine ? "justify-end" : "justify-start")}>
                    <div className={cn("max-w-[80%] rounded-lg px-3 py-2 text-sm", mine ? "bg-primary text-white" : "bg-page text-ink")}>
                      <p className="whitespace-pre-wrap break-words">{messageText(m)}</p>
                      <p className={cn("mt-1 text-[11px]", mine ? "text-white/75" : "text-muted")}>{formatDateTime(m.sent_at)}</p>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
        </QueryState>
        <div ref={bottom} />
      </div>
      {state === "forbidden" ? (
        <p role="alert" className="border-t border-border px-4 py-3 text-sm text-danger">You are not a participant in this conversation or your session has expired.</p>
      ) : (
        <form onSubmit={send} className="flex gap-2 border-t border-border p-3">
          <label htmlFor="msg" className="sr-only">Message</label>
          <textarea
            id="msg"
            rows={1}
            value={draft}
            maxLength={4000}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                (e.currentTarget.form as HTMLFormElement | null)?.requestSubmit();
              }
            }}
            placeholder="Write a message"
            className="max-h-32 min-h-10 flex-1 resize-none rounded-md border border-border px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/40"
          />
          <Button type="submit" loading={sending} disabled={!draft.trim()}>Send message</Button>
        </form>
      )}
    </div>
  );
}
