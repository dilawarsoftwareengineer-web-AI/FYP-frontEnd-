import { request, type APIRequestContext, type APIResponse, expect } from "@playwright/test";
import { API_URL } from "./env";

/** API client honouring the shared contract: vb_session cookie + vb_csrf double-submit. */
export class Api {
  private constructor(public ctx: APIRequestContext) {}

  static async anon(): Promise<Api> {
    return new Api(await request.newContext({ baseURL: API_URL }));
  }

  static async login(email: string, password: string): Promise<Api> {
    const api = await Api.anon();
    const res = await api.ctx.post("/api/auth/login", { data: { email, password } });
    expect(res.status(), `login ${email}: ${await res.text()}`).toBe(200);
    return api;
  }

  async csrf(): Promise<string> {
    const state = await this.ctx.storageState();
    return state.cookies.find((c) => c.name === "vb_csrf")?.value ?? "";
  }

  async get(path: string, params?: Record<string, string | number | boolean>): Promise<APIResponse> {
    return this.ctx.get(path, { params });
  }
  async send(method: "POST" | "PUT" | "PATCH" | "DELETE", path: string, opts: { data?: unknown; multipart?: Record<string, unknown> } = {}): Promise<APIResponse> {
    const headers = { "X-CSRF-Token": await this.csrf() };
    return this.ctx.fetch(path, { method, headers, data: opts.data, multipart: opts.multipart as never });
  }
  // eslint-disable-next-line @typescript-eslint/no-explicit-any -- generic JSON helper; callers narrow
  async json<T = any>(res: APIResponse, status: number): Promise<T> {
    const body = await res.text();
    expect(res.status(), body).toBe(status);
    return (body ? JSON.parse(body) : null) as T;
  }
  async dispose() { await this.ctx.dispose(); }
}

/** Assert the contract error envelope. */
export async function expectErrorEnvelope(res: APIResponse, status: number) {
  expect(res.status()).toBe(status);
  const body = await res.json();
  expect(body.error).toBeTruthy();
  expect(typeof body.error.code).toBe("string");
  expect(typeof body.error.message).toBe("string");
  expect(body).toHaveProperty("request_id");
}
