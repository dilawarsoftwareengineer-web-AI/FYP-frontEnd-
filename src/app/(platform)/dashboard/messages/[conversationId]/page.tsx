"use client";

import Link from "next/link";
import { Monogram } from "@/components/shared/monogram";
import { Fragment, use, useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Lock, MessagesSquare } from "lucide-react";
import { toast } from "sonner";
import { ChatMessage, ChatMessageBubble, ChatMessageList, ChatSystemMessage } from "@astryxdesign/core/Chat";
import { StatusDot } from "@astryxdesign/core/StatusDot";
import { messagingApi, toPage } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import type { Message } from "@/lib/api/types";
import { ChatSocket, type SocketState } from "@/lib/ws/chat-socket";
import { mergeMessages, messageText } from "@/lib/messages";
import { decryptMessage, encryptMessage, securityCode } from "@/lib/e2e";
import { onceCache } from "@/lib/once-cache";
import { ChatLock, useChatIdentity } from "@/components/messaging/chat-lock";
import { ConversationItems } from "@/components/messaging/conversation-list";
import { useAuth } from "@/providers/auth-provider";
import { EmptyState, ErrorState, InlineAlert, Skeleton } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { formatDate, humanize } from "@/lib/utils";

const STATE_LABEL: Record<SocketState, string> = {
  connecting: "Connecting",
  open: "Live",
  reconnecting: "Reconnecting",
  closed: "Disconnected",
  forbidden: "Not allowed",
};

const timeOf = (iso: string) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleTimeString("en-PK", { hour: "2-digit", minute: "2-digit" });
};
const dayOf = (iso: string) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const t = new Date();
  if (d.toDateString() === t.toDateString()) return "Today";
  t.setDate(t.getDate() - 1);
  if (d.toDateString() === t.toDateString()) return "Yesterday";
  return formatDate(d);
};

/** Conversation list shown beside the thread at >=1024 (spec 4.8). Mobile uses /messages for the list. */
function ConversationList({ activeId }: { activeId: string }) {
  const q = useQuery({ queryKey: ["conversations"], queryFn: () => messagingApi.conversations() });
  return (
    <aside aria-label="Conversations" className="hidden w-80 shrink-0 flex-col border-r border-border lg:flex">
      <div className="flex h-14 items-center border-b border-border px-4">
        <h2 className="text-base font-semibold text-ink">Messages</h2>
      </div>
      <div className="flex-1 overflow-y-auto">
        {q.isPending ? (
          <div className="space-y-3 p-4" role="status" aria-label="Loading conversations">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="space-y-1.5">
                <Skeleton className="h-3.5 w-32" />
                <Skeleton className="h-3 w-48" />
              </div>
            ))}
          </div>
        ) : q.isError ? (
          <div className="p-3"><ErrorState title="Could not load conversations" error={q.error} onRetry={() => q.refetch()} /></div>
        ) : q.data.items.length === 0 ? (
          <p className="p-4 text-sm text-muted">No other conversations.</p>
        ) : (
          <ConversationItems items={q.data.items} activeId={activeId} />
        )}
      </div>
    </aside>
  );
}

export default function ConversationPage({ params }: { params: Promise<{ conversationId: string }> }) {
  const { conversationId } = use(params);
  const { user } = useAuth();
  const qc = useQueryClient();
  const key = ["messages", conversationId];
  const q = useQuery({ queryKey: key, queryFn: async () => toPage(await messagingApi.messages(conversationId), 1, 200).items });
  const convs = useQuery({
    queryKey: ["conversations"],
    queryFn: () => messagingApi.conversations(),
    refetchInterval: 15_000, // notices when the other side sets up secure chat
  });
  const conv = convs.data?.items.find((c) => String(c.conv_id) === conversationId);
  const chat = useChatIdentity(user?.user_id);
  const peerKey = conv?.peer_key ?? null;
  const [plain, setPlain] = useState<Record<number, string | null>>({});
  const [code, setCode] = useState<string | null>(null);
  const [state, setState] = useState<SocketState>("connecting");
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [decrypted] = useState(() => onceCache<string>()); // plaintext stays in memory, for this page only
  const socketRef = useRef<ChatSocket | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const s = new ChatSocket({
      convId: conversationId,
      onState: (next) => {
        setState(next);
        // Catch up on anything sent before the socket joined or while it was reconnecting.
        if (next === "open") qc.invalidateQueries({ queryKey: ["messages", conversationId] });
      },
      onError: (msg) => {
        toast.error(msg);
        qc.invalidateQueries({ queryKey: ["conversations"] }); // picks up a changed chat key
      },
      onMessage: (m) => {
        qc.setQueryData<Message[]>(["messages", conversationId], (cur) => mergeMessages(cur ?? [], [m]));
        qc.invalidateQueries({ queryKey: ["conversations"] });
      },
    });
    socketRef.current = s;
    s.connect();
    messagingApi
      .markRead(conversationId)
      .then(() => {
        qc.invalidateQueries({ queryKey: ["conversations"] });
        qc.invalidateQueries({ queryKey: ["notifications"] });
      })
      .catch(() => undefined);
    return () => s.close();
  }, [conversationId, qc]);

  // Decrypt in the browser; the server only ever holds ciphertext.
  useEffect(() => {
    const me = chat.identity;
    if (!me || !q.data) return;
    let live = true;
    Promise.all(
      q.data
        .filter((m) => m.e2e)
        .map(async (m) => [
          m.msg_id,
          await decrypted(`${me.publicKey}:${m.msg_id}`, () => decryptMessage(me, m.e2e!, conversationId, m.sender_id, m.sender_id === user?.user_id)),
        ] as const),
    ).then((entries) => {
      if (live) setPlain(Object.fromEntries(entries));
    });
    return () => {
      live = false;
    };
  }, [chat.identity, q.data, conversationId, user?.user_id, decrypted]);

  useEffect(() => {
    if (chat.identity && peerKey) securityCode(chat.identity.publicKey, peerKey).then(setCode);
  }, [chat.identity, peerKey]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [q.data?.length, plain]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const body = draft.trim();
    if (!body || !chat.identity || !peerKey || !user) return;
    setSending(true);
    try {
      const sealed = await encryptMessage(chat.identity, peerKey, conversationId, user.user_id, body);
      const viaSocket = socketRef.current?.send(sealed) ?? false;
      if (!viaSocket) {
        const m = await messagingApi.send(conversationId, sealed);
        qc.setQueryData<Message[]>(key, (cur) => mergeMessages(cur ?? [], [m]));
      }
      setDraft("");
    } catch (err) {
      toast.error(errorMessage(err));
    } finally {
      setSending(false);
    }
  }

  const grouped = useMemo(() => {
    const out: { day: string; items: Message[] }[] = [];
    for (const m of q.data ?? []) {
      const d = dayOf(m.sent_at);
      const last = out[out.length - 1];
      if (last && last.day === d) last.items.push(m);
      else out.push({ day: d, items: [m] });
    }
    return out;
  }, [q.data]);

  const title = conv?.counterpart_name ?? "Conversation";
  const [details, setDetails] = useState(false);

  return (
    <div className="relative -mx-4 -mb-10 -mt-6 flex h-[calc(100dvh-3.5rem)] min-h-[420px] overflow-hidden border-border bg-surface sm:m-0 sm:h-[calc(100dvh-8rem)] sm:rounded-lg sm:border">
      <ConversationList activeId={conversationId} />
      <section aria-labelledby="conv-title" className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center justify-between gap-3 border-b border-border px-2 sm:px-4">
          <div className="flex min-w-0 items-center gap-1">
            <Link
              href="/dashboard/messages"
              aria-label="Back to conversations"
              className="inline-flex size-11 shrink-0 items-center justify-center rounded-md text-muted hover:bg-hover hover:text-ink lg:hidden"
            >
              <ArrowLeft className="size-4" aria-hidden />
            </Link>
            <div className="min-w-0 lg:pl-0">
              <h1 id="conv-title" className="truncate text-base font-semibold text-ink">{title}</h1>
              {conv?.counterpart_role && <p className="text-xs text-muted">{humanize(conv.counterpart_role)}</p>}
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
          <p className="flex shrink-0 items-center gap-2 text-xs text-muted" role="status" aria-live="polite">
            <span className="inline-flex" aria-hidden>
              <StatusDot variant={state === "open" ? "success" : state === "forbidden" ? "error" : "warning"} label={STATE_LABEL[state]} />
            </span>
            {STATE_LABEL[state]}
            <span className="hidden items-center gap-1 sm:inline-flex">
              <Lock className="ml-2 size-3.5" aria-hidden />
              <span title={code ? `Security code ${code}. It should match on both sides.` : undefined}>End-to-end encrypted</span>
            </span>
          </p>
          <Button size="sm" variant="ghost" aria-expanded={details} aria-controls="conv-details" onClick={() => setDetails((v) => !v)}>Details</Button>
          </div>
        </header>
        <div className="flex-1 overflow-y-auto px-4 py-4 sm:px-6">
          {!chat.identity ? (
            <ChatLock chat={chat} />
          ) : q.isPending ? (
            <div className="space-y-3" role="status" aria-label="Loading messages">
              <Skeleton className="h-10 w-1/2" />
              <Skeleton className="ml-auto h-10 w-2/5" />
              <Skeleton className="h-14 w-3/5" />
            </div>
          ) : q.isError ? (
            <ErrorState title="Could not load messages" error={q.error} onRetry={() => q.refetch()} />
          ) : q.data.length === 0 ? (
            <EmptyState bordered={false} icon={MessagesSquare} title="No messages yet" description="Send the first message." />
          ) : (
            <ChatMessageList density="compact">
              {grouped.map((g) => (
                <Fragment key={g.day}>
                  <ChatSystemMessage variant="divider">{g.day}</ChatSystemMessage>
                  {g.items.map((m) => {
                    const mine = m.sender_id === user?.user_id;
                    return (
                      <ChatMessage
                        key={m.msg_id}
                        sender={mine ? "user" : "assistant"}
                        // Names the message for screen readers: "You" or the other person.
                        name={<span className="sr-only">{mine ? "You" : title}</span>}
                        metadata={<time className="tabular" dateTime={m.sent_at}>{timeOf(m.sent_at)}</time>}
                      >
                        <ChatMessageBubble>
                          <span className="whitespace-pre-wrap wrap-anywhere">
                            {m.e2e ? (plain[m.msg_id] === null ? "This message cannot be read with your current chat key." : (plain[m.msg_id] ?? "Decrypting…")) : messageText(m)}
                          </span>
                        </ChatMessageBubble>
                      </ChatMessage>
                    );
                  })}
                </Fragment>
              ))}
            </ChatMessageList>
          )}
          <div ref={bottom} />
        </div>
        {chat.identity && code && (
          <p className="border-t border-border px-4 py-1 text-center text-[11px] text-muted">Security code {code}</p>
        )}
        {chat.identity && convs.data && !peerKey && (
          <p role="status" className="border-t border-border px-4 py-2 text-sm text-muted">
            {title} has not set up secure chat yet. They have been asked to; you can send once they do.
          </p>
        )}
        {!chat.identity ? null : state === "forbidden" ? (
          <div className="border-t border-border p-3">
            <InlineAlert tone="danger" title="You cannot send messages here">
              You are not a participant in this conversation or your session has expired.
            </InlineAlert>
          </div>
        ) : (
          <form onSubmit={send} className="sticky bottom-0 flex items-end gap-2 border-t border-border bg-surface p-3">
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
              className="max-h-32 min-h-10 flex-1 resize-none rounded-md border border-border-strong bg-surface px-3 py-2 text-sm text-ink placeholder:text-faint focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15"
            />
            <Button type="submit" loading={sending} loadingLabel="Sending" disabled={!draft.trim() || !peerKey}>Send</Button>
          </form>
        )}
      </section>
      {details && (
        <aside id="conv-details" aria-label="Conversation details" className="absolute inset-y-0 right-0 z-10 w-72 overflow-y-auto border-l border-border bg-surface p-4 text-sm lg:static">
          <div className="flex items-center gap-3">
            <Monogram name={title} />
            <div className="min-w-0">
              <p className="font-semibold text-ink wrap-anywhere">{title}</p>
              {conv?.counterpart_role && <p className="text-xs text-muted">{humanize(conv.counterpart_role)}</p>}
            </div>
          </div>
          {conv?.counterpart_role === "investor" && conv.counterpart_id && (
            <Link href={`/dashboard/investors/${conv.counterpart_id}`} className="mt-3 inline-block text-primary hover:underline">View profile</Link>
          )}
          <p className="mt-4 text-ink-2">Messages are encrypted on your device. Only you and {title} can read them.</p>
          {code && <p className="mt-2 text-muted">Security code <span className="tabular text-ink">{code}</span>. It should match on both sides.</p>}
        </aside>
      )}
    </div>
  );
}
