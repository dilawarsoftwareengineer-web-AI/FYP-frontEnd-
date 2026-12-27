/**
 * Central typed HTTP client for the VentureBridge FastAPI backend.
 *
 * Contract:
 *  - Base URL: NEXT_PUBLIC_API_URL (default http://localhost:8000); all REST under /api.
 *  - Auth: HttpOnly JWT cookie `vb_session` (sent automatically via credentials: "include").
 *  - CSRF: double-submit cookie `vb_csrf` echoed in header `X-CSRF-Token` on mutating requests.
 *  - Errors: {"error": {"code", "message", "details"}, "request_id"}.
 */

import { parseApiJson } from "./time";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export const CSRF_COOKIE = "vb_csrf";
export const CSRF_HEADER = "X-CSRF-Token";
export const CSRF_PATH = "/api/auth/csrf";
/** Fallback when the API is on another site and its cookie is not readable from JS. */
let csrfFromBody: string | null = null;
export function resetCsrfCache() {
  csrfFromBody = null;
}

export type ApiErrorKind =
  | "network"
  | "unauthorized"
  | "forbidden"
  | "not_found"
  | "validation"
  | "conflict"
  | "rate_limited"
  | "server"
  | "unavailable"
  | "unknown";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;
  readonly requestId: string | null;
  readonly kind: ApiErrorKind;

  constructor(opts: {
    status: number;
    code: string;
    message: string;
    details?: unknown;
    requestId?: string | null;
  }) {
    super(opts.message);
    this.name = "ApiError";
    this.status = opts.status;
    this.code = opts.code;
    this.details = opts.details ?? null;
    this.requestId = opts.requestId ?? null;
    this.kind = kindForStatus(opts.status);
  }

  /** Field-level validation messages if the backend supplied them. */
  fieldErrors(): Record<string, string> {
    const out: Record<string, string> = {};
    const d = this.details;
    if (Array.isArray(d)) {
      for (const item of d) {
        if (item && typeof item === "object") {
          const rec = item as { loc?: unknown; field?: unknown; msg?: unknown; message?: unknown };
          const loc = Array.isArray(rec.loc) ? rec.loc[rec.loc.length - 1] : rec.field;
          const msg = rec.msg ?? rec.message;
          if (typeof loc === "string" && typeof msg === "string") out[loc] = msg;
        }
      }
    } else if (d && typeof d === "object") {
      for (const [k, v] of Object.entries(d as Record<string, unknown>)) {
        if (typeof v === "string") out[k] = v;
      }
    }
    return out;
  }
}

export function kindForStatus(status: number): ApiErrorKind {
  if (status === 0) return "network";
  if (status === 401) return "unauthorized";
  if (status === 403) return "forbidden";
  if (status === 404) return "not_found";
  if (status === 409) return "conflict";
  if (status === 400 || status === 413 || status === 415 || status === 422) return "validation";
  if (status === 429) return "rate_limited";
  if (status === 503 || status === 504) return "unavailable";
  if (status >= 500) return "server";
  return "unknown";
}

export function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const parts = document.cookie ? document.cookie.split(";") : [];
  for (const part of parts) {
    const [k, ...rest] = part.trim().split("=");
    if (k === name) return decodeURIComponent(rest.join("="));
  }
  return null;
}

export type QueryValue = string | number | boolean | null | undefined | Array<string | number>;

export function buildQuery(params?: Record<string, QueryValue>): string {
  if (!params) return "";
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v === undefined || v === null || v === "") continue;
    if (Array.isArray(v)) v.forEach((x) => sp.append(k, String(x)));
    else sp.append(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  query?: Record<string, QueryValue>;
  body?: unknown;
  /** Raw body (e.g. FormData); bypasses JSON encoding. */
  rawBody?: BodyInit;
  signal?: AbortSignal;
  /** Return the Response as a Blob (e.g. PDF report). */
  asBlob?: boolean;
  fetchImpl?: typeof fetch;
}

const MUTATING = new Set(["POST", "PUT", "PATCH", "DELETE"]);

/** Listeners notified when any request returns 401 (session expired). */
const unauthorizedListeners = new Set<() => void>();
export function onUnauthorized(fn: () => void): () => void {
  unauthorizedListeners.add(fn);
  return () => unauthorizedListeners.delete(fn);
}

async function parseError(res: Response): Promise<ApiError> {
  let code = `http_${res.status}`;
  let message = defaultMessage(res.status);
  let details: unknown = null;
  let requestId: string | null = res.headers.get("x-request-id");
  try {
    const data = (await res.json()) as unknown;
    if (data && typeof data === "object") {
      const env = data as {
        error?: { code?: string; message?: string; details?: unknown };
        request_id?: string;
        detail?: unknown;
      };
      if (env.error) {
        code = env.error.code || code;
        message = env.error.message || message;
        details = env.error.details ?? null;
      } else if (env.detail !== undefined) {
        // FastAPI default shape fallback
        if (typeof env.detail === "string") message = env.detail;
        else details = env.detail;
      }
      if (env.request_id) requestId = env.request_id;
    }
  } catch {
    /* non-JSON body */
  }
  return new ApiError({ status: res.status, code, message, details, requestId });
}

export function defaultMessage(status: number): string {
  switch (kindForStatus(status)) {
    case "network":
      return "Unable to reach the server. Check your connection and try again.";
    case "unauthorized":
      return "Your session has expired. Please log in again.";
    case "forbidden":
      return "You do not have permission to perform this action.";
    case "not_found":
      return "The requested resource was not found.";
    case "validation":
      return "Some of the information provided is invalid.";
    case "conflict":
      return "This action conflicts with the current state.";
    case "rate_limited":
      return "Too many attempts. Please wait and try again.";
    case "unavailable":
      return "The service is temporarily unavailable. Please try again.";
    case "server":
      return "Something went wrong on our side. Please try again.";
    default:
      return "Unexpected error.";
  }
}

export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const method = opts.method ?? "GET";
  const headers: Record<string, string> = { Accept: opts.asBlob ? "*/*" : "application/json" };
  let body: BodyInit | undefined;
  if (opts.rawBody !== undefined) {
    body = opts.rawBody;
  } else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }
  const doFetch = opts.fetchImpl ?? fetch;
  if (MUTATING.has(method)) {
    let csrf = readCookie(CSRF_COOKIE) ?? csrfFromBody;
    if (!csrf && typeof document !== "undefined") {
      // Bootstrap the double-submit cookie (backend: GET /api/auth/csrf, also returns the token).
      try {
        const r = await doFetch(`${API_BASE_URL}${CSRF_PATH}`, { credentials: "include" });
        const body = (await r.json().catch(() => null)) as { csrf_token?: string } | null;
        if (body?.csrf_token) csrfFromBody = body.csrf_token;
      } catch {
        /* surfaced by the real request below */
      }
      csrf = readCookie(CSRF_COOKIE) ?? csrfFromBody;
    }
    if (csrf) headers[CSRF_HEADER] = csrf;
  }
  let res: Response;
  try {
    res = await doFetch(`${API_BASE_URL}${path}${buildQuery(opts.query)}`, {
      method,
      headers,
      body,
      credentials: "include",
      signal: opts.signal,
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError({ status: 0, code: "network_error", message: defaultMessage(0) });
  }
  if (!res.ok) {
    const err = await parseError(res);
    if (res.status === 401 && !path.startsWith("/api/auth/")) {
      unauthorizedListeners.forEach((fn) => fn());
    }
    throw err;
  }
  if (opts.asBlob) return (await res.blob()) as unknown as T;
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return (text ? parseApiJson(text) : undefined) as T;
}

export const api = {
  get: <T>(path: string, query?: Record<string, QueryValue>, signal?: AbortSignal) =>
    apiRequest<T>(path, { query, signal }),
  post: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body }),
  put: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "PUT", body }),
  patch: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "PATCH", body }),
  delete: <T>(path: string) => apiRequest<T>(path, { method: "DELETE" }),
  upload: <T>(path: string, form: FormData) =>
    apiRequest<T>(path, { method: "POST", rawBody: form }),
  blob: (path: string) => apiRequest<Blob>(path, { asBlob: true }),
};

/** WebSocket URL derived from the API base (http->ws, https->wss). */
export function wsUrl(path: string): string {
  return API_BASE_URL.replace(/^http/, "ws") + path;
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return "Unexpected error.";
}
