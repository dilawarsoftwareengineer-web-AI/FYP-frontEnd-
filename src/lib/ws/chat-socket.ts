import { wsUrl } from "@/lib/api/client";
import type { Message } from "@/lib/api/types";
import type { Envelope } from "@/lib/e2e";
import { parseApiJson } from "@/lib/api/time";

export type SocketState = "connecting" | "open" | "reconnecting" | "closed" | "forbidden";

export interface ChatSocketOptions {
  convId: number | string;
  onMessage: (m: Message) => void;
  onState: (s: SocketState) => void;
  onError?: (message: string) => void;
  /** Injected for tests. */
  WebSocketImpl?: typeof WebSocket;
  maxDelayMs?: number;
}

/** Exponential backoff with cap: 500ms, 1s, 2s, 4s ... maxDelay. */
export function backoffDelay(attempt: number, maxDelayMs = 15_000): number {
  return Math.min(maxDelayMs, 500 * 2 ** attempt);
}

/**
 * WebSocket client for /ws/chat/{conv_id} (API-19). The session cookie authenticates the
 * handshake. Reconnects with backoff except on close codes 4401/4403 (auth / not a participant).
 */
export class ChatSocket {
  private ws: WebSocket | null = null;
  private attempt = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private stopped = false;

  constructor(private readonly opts: ChatSocketOptions) {}

  connect() {
    this.stopped = false;
    const Impl = this.opts.WebSocketImpl ?? WebSocket;
    this.opts.onState(this.attempt === 0 ? "connecting" : "reconnecting");
    const ws = new Impl(wsUrl(`/ws/chat/${this.opts.convId}`));
    this.ws = ws;
    ws.onopen = () => {
      this.attempt = 0;
      this.opts.onState("open");
    };
    ws.onmessage = (ev: MessageEvent) => {
      try {
        const data = parseApiJson(String(ev.data)) as Message & { type?: string; message?: string };
        if (data?.type === "error") this.opts.onError?.(data.message ?? "Message could not be sent.");
        else if (data && typeof data.msg_id !== "undefined") this.opts.onMessage(data);
      } catch {
        /* ignore malformed frames */
      }
    };
    ws.onclose = (ev: CloseEvent) => {
      this.ws = null;
      if (this.stopped) return this.opts.onState("closed");
      if (ev.code === 4401 || ev.code === 4403) return this.opts.onState("forbidden");
      this.scheduleReconnect();
    };
    ws.onerror = () => {
      /* onclose follows and handles reconnect */
    };
  }

  private scheduleReconnect() {
    const delay = backoffDelay(this.attempt, this.opts.maxDelayMs);
    this.attempt += 1;
    this.opts.onState("reconnecting");
    this.timer = setTimeout(() => this.connect(), delay);
  }

  /** Returns false if the socket is not open (caller should fall back to REST). */
  send(e2e: Envelope): boolean {
    if (!this.ws || this.ws.readyState !== 1) return false;
    this.ws.send(JSON.stringify({ type: "message", e2e }));
    return true;
  }

  close() {
    this.stopped = true;
    if (this.timer) clearTimeout(this.timer);
    this.ws?.close(1000);
    this.ws = null;
  }
}
