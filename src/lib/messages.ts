import type { Message } from "@/lib/api/types";

/** Merge messages by msg_id (dedupes socket echoes of REST sends) and sort chronologically. */
export function mergeMessages(current: Message[], incoming: Message[]): Message[] {
  const map = new Map<number, Message>();
  for (const m of current) map.set(m.msg_id, m);
  for (const m of incoming) map.set(m.msg_id, { ...map.get(m.msg_id), ...m });
  return [...map.values()].sort((a, b) => a.sent_at.localeCompare(b.sent_at) || a.msg_id - b.msg_id);
}

/** Backend decrypts for participants; accept either `body` or `ciphertext` field (API-18/19). */
export function messageText(m: Message): string {
  return m.body ?? m.ciphertext ?? "";
}
