/** Registration details, official checks and the TS-2 preview. Field names match the API. */
import { api } from "./client";

export interface Registration {
  legal_form: string | null;
  taxpayer_type: string | null;
  legal_name: string | null;
  trading_name: string | null;
  registration_authority: string | null;
  incorporation_date: string | null;
  registration_in_progress: boolean;
  registration_number: string | null;
  ntn_number: string | null;
  masked_cnic: string | null;
  ntn_format: "valid" | "missing";
}

export interface OfficialCheck {
  kind: string;
  name: string;
  portal_url: string;
  automatic: boolean;
  missing_for_automatic: string | null;
  state: string;
  observed_at: string | null;
  basis: string | null;
  identifiers?: Record<string, string | null>;
  revision?: string;
}

export interface Ts2Result {
  d: number;
  s: number;
  r: number;
  subtotal: number;
  published: number | null;
  cap_reason: string | null;
  badge: "verified" | "pending" | "not_verified";
  accepted_count: number;
  blockers: string[];
  documents: { doc_type: string; label: string; state: string; points: number; maximum: number; required: boolean; note: string | null }[];
  legacy: { trust_score: number | null; badge: string; tier: string | null };
  evaluated_at: string;
}

export interface Exemption {
  status: "requested" | "approved" | "rejected";
  basis: string;
  decision_reason: string | null;
  next_check: string | null;
}

export interface TrustCase {
  preview_enabled: boolean;
  registration: Registration;
  checks: OfficialCheck[];
  exemption: Exemption | null;
  assessment: Ts2Result | null;
  /** Present for administrators only. */
  atl?: AtlLookup;
}

export interface AtlLookup {
  status: "MATCHED" | "MISMATCHED" | "NOT_FOUND" | "INCONCLUSIVE" | "PROVIDER_UNAVAILABLE" | "NOT_RUN";
  release_date: string | null;
  stale: boolean | null;
  listed: boolean | null;
  name_comparison: "matches" | "differs" | "not_available" | null;
}

export interface AtlSnapshot {
  id: number;
  release_date: string;
  status: "staged" | "active" | "retired";
  rows: number;
  summary: { rejected?: Record<string, number>; conflicting_duplicates?: number; has_names?: boolean };
  acquisition_note: string;
  provenance_review: string | null;
  imported_at: string;
}

export interface AtlList {
  mode: string;
  max_age_days: number;
  active_age_days: number | null;
  stale: boolean;
  official_download: string;
  items: AtlSnapshot[];
}

export type RegistrationInput = Partial<Omit<Registration, "masked_cnic" | "ntn_format">>;

export interface CheckInput {
  kind: string;
  revision: string;
  outcome: string;
  reason: string;
  evidence_reference: string | null;
  identifier_matches: boolean;
  name_matches: boolean;
  observed_at: string;
}

export const trustApi = {
  atl: () => api.get<AtlList>("/api/admin/atl"),
  atlImport: (form: FormData) => api.upload<AtlSnapshot>("/api/admin/atl/imports", form),
  atlActivate: (id: number, body: { provenance_review: string; allow_regression: boolean }) => api.post<AtlSnapshot>(`/api/admin/atl/${id}/activate`, body),
  atlDiscard: (id: number) => api.delete<void>(`/api/admin/atl/${id}`),
  mine: () => api.get<TrustCase>("/api/businesses/me/verification"),
  saveRegistration: (body: RegistrationInput) => api.patch<Registration>("/api/businesses/me/registration", body),
  requestExemption: (basis: string) => api.post<Exemption>("/api/businesses/me/return-exemption", { basis }),
  adminCase: (businessId: number) => api.get<TrustCase>(`/api/admin/official-checks/${businessId}`),
  recordCheck: (businessId: number, body: CheckInput) => api.post<unknown>(`/api/admin/official-checks/${businessId}`, body),
  decideExemption: (businessId: number, body: { decision: "approved" | "rejected"; reason: string; next_check: string | null }) =>
    api.post<unknown>(`/api/admin/official-checks/${businessId}/exemption/decision`, body),
};
