import { describe, expect, it } from "vitest";
import { apiRequest } from "./client";
import { parseApiJson } from "./time";

describe("API times", () => {
  it("reads a time without a zone as UTC", () => {
    const r = parseApiJson('{"sent_at":"2026-12-27T09:55:00.123456","items":[{"created_at":"2026-12-27T09:55:00"}]}') as {
      sent_at: string; items: { created_at: string }[];
    };
    expect(r.sent_at).toBe("2026-12-27T09:55:00.123456Z");
    expect(Date.parse(r.items[0].created_at)).toBe(Date.UTC(2026, 11, 27, 9, 55));
  });

  it("does not shift times that already have a zone", () => {
    for (const t of ["2026-12-27T09:55:00Z", "2026-12-27T09:55:00+00:00", "2026-12-27T14:55:00.5+05:00"]) {
      expect((parseApiJson(JSON.stringify({ sent_at: t })) as { sent_at: string }).sent_at).toBe(t);
    }
  });

  it("leaves dates, other fields and non-strings alone", () => {
    const body = { list_date: "2026-12-27", due_by: "2026-12-27", note: "2026-12-27T09:55:00", saved_by: 3, end: null };
    expect(parseApiJson(JSON.stringify(body))).toEqual(body);
  });

  it("applies to every API response", async () => {
    const fetchImpl = (async () => new Response('{"created_at":"2026-12-27T09:55:00"}')) as typeof fetch;
    await expect(apiRequest("/api/x", { fetchImpl })).resolves.toEqual({ created_at: "2026-12-27T09:55:00Z" });
  });
});
