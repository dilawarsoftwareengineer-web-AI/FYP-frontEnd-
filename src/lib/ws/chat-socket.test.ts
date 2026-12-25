import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ChatSocket, type SocketState } from "./chat-socket";

class FakeWS {
  static instances: FakeWS[] = [];
  readyState = 0;
  sent: string[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((e: { data: string }) => void) | null = null;
  onclose: ((e: { code: number }) => void) | null = null;
  onerror: (() => void) | null = null;
  constructor(public url: string) {
    FakeWS.instances.push(this);
  }
  send(d: string) {
    this.sent.push(d);
  }
  close() {
    this.readyState = 3;
  }
  open() {
    this.readyState = 1;
    this.onopen?.();
  }
}

beforeEach(() => {
  FakeWS.instances = [];
  vi.useFakeTimers();
});
afterEach(() => vi.useRealTimers());

function make() {
  const states: SocketState[] = [];
  const msgs: unknown[] = [];
  const s = new ChatSocket({
    convId: 7,
    onState: (x) => states.push(x),
    onMessage: (m) => msgs.push(m),
    WebSocketImpl: FakeWS as unknown as typeof WebSocket,
  });
  return { s, states, msgs };
}

describe("ChatSocket", () => {
  it("connects to the chat URL, delivers frames and sends", () => {
    const { s, states, msgs } = make();
    s.connect();
    const ws = FakeWS.instances[0];
    expect(ws.url).toBe("ws://localhost:8000/ws/chat/7");
    const sealed = { ciphertext: "c", iv: "i", sender_key: "s", recipient_key: "r" };
    expect(s.send(sealed)).toBe(false);
    ws.open();
    expect(states).toEqual(["connecting", "open"]);
    ws.onmessage?.({ data: JSON.stringify({ msg_id: 1, sender_id: 2, ciphertext: "x", sent_at: "t" }) });
    ws.onmessage?.({ data: "not json" });
    expect(msgs).toHaveLength(1);
    expect(s.send(sealed)).toBe(true);
    expect(JSON.parse(ws.sent[0])).toEqual({ type: "message", e2e: sealed });
  });

  it("reconnects with backoff after an abnormal close", () => {
    const { s, states } = make();
    s.connect();
    FakeWS.instances[0].onclose?.({ code: 1006 });
    expect(states.at(-1)).toBe("reconnecting");
    vi.advanceTimersByTime(500);
    expect(FakeWS.instances).toHaveLength(2);
    s.close();
  });

  it("does not reconnect on 4403", () => {
    const { s, states } = make();
    s.connect();
    FakeWS.instances[0].onclose?.({ code: 4403 });
    vi.advanceTimersByTime(60_000);
    expect(FakeWS.instances).toHaveLength(1);
    expect(states.at(-1)).toBe("forbidden");
    s.close();
  });
});
