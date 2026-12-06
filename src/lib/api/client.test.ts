import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiRequest, buildQuery, kindForStatus, onUnauthorized } from "./client";
import { normaliseSearch, toPage } from "./endpoints";

function jsonResponse(status: number, body: unknown, headers: Record<string, string> = {}) {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

afterEach(() => {
  document.cookie = "vb_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
});

describe("apiRequest", () => {
  it("sends credentials and parses JSON", async () => {
    const f = vi.fn().mockResolvedValue(jsonResponse(200, { ok: 1 }));
    const r = await apiRequest<{ ok: number }>("/api/x", { fetchImpl: f });
    expect(r).toEqual({ ok: 1 });
    const [url, init] = f.mock.calls[0];
    expect(url).toBe("http://localhost:8000/api/x");
    expect(init.credentials).toBe("include");
    expect(init.headers["X-CSRF-Token"]).toBeUndefined();
  });

  it("attaches the CSRF header from the vb_csrf cookie on mutating requests", async () => {
    document.cookie = "vb_csrf=tok123; path=/";
    const f = vi.fn().mockResolvedValue(jsonResponse(200, {}));
    await apiRequest("/api/x", { method: "POST", body: { a: 1 }, fetchImpl: f });
    const init = f.mock.calls[0][1];
    expect(init.headers["X-CSRF-Token"]).toBe("tok123");
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(init.body).toBe('{"a":1}');
  });

  it("bootstraps the CSRF cookie via /api/csrf when missing", async () => {
    const f = vi.fn().mockImplementation(async (url: string) => {
      if (url.endsWith("/api/auth/csrf")) document.cookie = "vb_csrf=fresh; path=/";
      return jsonResponse(200, {});
    });
    await apiRequest("/api/x", { method: "PUT", body: {}, fetchImpl: f });
    expect(f.mock.calls[0][0]).toBe("http://localhost:8000/api/auth/csrf");
    expect(f.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("fresh");
  });

  it("maps the error envelope into ApiError", async () => {
    const f = vi.fn().mockResolvedValue(
      jsonResponse(422, { error: { code: "validation_error", message: "Bad input", details: [{ loc: ["body", "name"], msg: "required" }] }, request_id: "req-1" }),
    );
    const err = (await apiRequest("/api/x", { fetchImpl: f }).catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("validation_error");
    expect(err.message).toBe("Bad input");
    expect(err.requestId).toBe("req-1");
    expect(err.kind).toBe("validation");
    expect(err.fieldErrors()).toEqual({ name: "required" });
  });

  it("reports network failures with status 0", async () => {
    const f = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
    const err = (await apiRequest("/api/x", { fetchImpl: f }).catch((e) => e)) as ApiError;
    expect(err.status).toBe(0);
    expect(err.kind).toBe("network");
  });

  it("notifies unauthorized listeners on 401 outside auth routes", async () => {
    const listener = vi.fn();
    const off = onUnauthorized(listener);
    const f = vi.fn().mockResolvedValue(jsonResponse(401, { error: { code: "unauthorized", message: "no" } }));
    await apiRequest("/api/businesses/me", { fetchImpl: f }).catch(() => undefined);
    await apiRequest("/api/auth/me", { fetchImpl: f }).catch(() => undefined);
    off();
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("returns undefined for 204", async () => {
    const f = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    expect(await apiRequest("/api/x", { method: "DELETE", fetchImpl: f })).toBeUndefined();
  });
});

describe("helpers", () => {
  it("buildQuery skips empty values and repeats arrays", () => {
    expect(buildQuery({ a: 1, b: "", c: undefined, d: null, e: ["x", "y"], f: false })).toBe("?a=1&e=x&e=y&f=false");
    expect(buildQuery({})).toBe("");
  });
  it("kindForStatus", () => {
    expect(kindForStatus(403)).toBe("forbidden");
    expect(kindForStatus(413)).toBe("validation");
    expect(kindForStatus(504)).toBe("unavailable");
    expect(kindForStatus(500)).toBe("server");
  });
  it("normaliseSearch accepts both response shapes", () => {
    expect(normaliseSearch({ count: 3, results: [] }, 2, 10)).toEqual({ items: [], total: 3, page: 2, size: 10 });
    const env = { items: [], total: 0, page: 1, size: 20 };
    expect(normaliseSearch(env, 1, 20)).toBe(env);
  });
  it("toPage normalises arrays and envelopes", () => {
    expect(toPage([1, 2])).toEqual({ items: [1, 2], total: 2, page: 1, size: 20 });
    expect(toPage({ items: [1], total: 9, page: 2, size: 1 })).toEqual({ items: [1], total: 9, page: 2, size: 1 });
    expect(toPage(null)).toEqual({ items: [], total: 0, page: 1, size: 20 });
  });
});
