/** All credentials come from env vars; nothing is hard-coded. */
export const API_URL = process.env.API_URL ?? process.env.E2E_API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export const FRONTEND_URL = process.env.FRONTEND_URL ?? process.env.E2E_BASE_URL ?? "http://localhost:3000";

function req(name: string): string {
  const v = process.env[name];
  if (!v) throw new Error(`Missing required env var ${name} (see e2e/README.md)`);
  return v;
}

export const accounts = {
  get business() { return { email: req("E2E_BUSINESS_EMAIL"), password: req("E2E_BUSINESS_PASSWORD") }; },
  get investor() { return { email: req("E2E_INVESTOR_EMAIL"), password: req("E2E_INVESTOR_PASSWORD") }; },
  get admin() { return { email: req("E2E_ADMIN_EMAIL"), password: req("E2E_ADMIN_PASSWORD") }; },
};

/** Unique-per-run suffix so registration tests never collide. */
export const runId = `${Date.now()}${Math.floor(process.hrtime()[1] % 1000)}`;
export const SAMPLE_DOC = process.env.E2E_SAMPLE_DOC; // path to a real CNIC/registration image for OCR
