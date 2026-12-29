/** Verification checks, decisions, appeal, warning lists and labels. */
import { api } from "./client";

export type Decision = "approve" | "reject" | "resubmission" | "escalate";

export const REASON_CODES: Record<Decision, Record<string, string>> = {
  approve: {
    documents_consistent: "Documents are consistent",
    official_source_confirmed: "Confirmed on an official source",
    flags_explained: "Flags were explained",
  },
  reject: {
    details_mismatch: "Details do not match",
    not_found_in_registry: "Not found or not active in the registry",
    warning_list_confirmed: "Listed on a warning list",
    documents_not_acceptable: "Documents are not acceptable",
  },
  resubmission: { unreadable: "Unreadable", wrong_document: "Wrong document", outdated: "Out of date", incomplete: "Incomplete" },
  escalate: { second_opinion: "Needs a second opinion", suspected_alteration: "Suspected alteration", policy_question: "Policy question" },
};

export interface Labels {
  documents_checked: { met: boolean; date: string | null; label: string; meaning: string };
  official_source: { items: { code: string; name: string; date: string }[]; label: string; meaning: string };
  disclaimer: string;
}

export interface AppealState {
  can_appeal: boolean;
  needs_new_evidence: boolean;
  status: "open" | "granted" | "upheld" | null;
  statement?: string;
  response?: string | null;
}

export interface DecisionRecord {
  id: number;
  decision: string;
  reason: string;
  note: string;
  created_at: string;
  internal_note?: string | null;
  outcome?: string;
}

export interface MyReview {
  to_fix: { code: string; name: string; message: string }[];
  decisions: DecisionRecord[];
  labels: Labels;
  appeal: AppealState;
  former_names: string[];
  directors: string[];
}

export interface Check {
  id: number;
  code: string;
  name: string;
  result: "pass" | "flag" | "not_checked" | "not_applicable";
  source: string;
  evidence: Record<string, unknown>;
  performed_by: number | null;
  performed_at: string;
  override_reason: string | null;
}

export interface ReviewView {
  badge: string;
  checks: Check[];
  check_history: Check[];
  decisions: DecisionRecord[];
  corrections: { document_id: number; field: string; original: string | null; corrected: string; created_at: string }[];
  former_names: string[];
  directors: string[];
  appeal: AppealState;
  labels: Labels;
  sources: Record<string, string>;
}

export interface ManualCheckInput {
  status: string;
  source_url: string;
  registration_number?: string;
  list_date?: string;
  note?: string;
}

export interface WarningLists {
  items: { list_type: string; list_date: string; source_url: string; entries: number }[];
  columns: string[];
  threshold: number;
}

const admin = "/api/admin/verifications";

export const reviewApi = {
  mine: () => api.get<MyReview>("/api/verification/review"),
  declare: (former_names: string[], directors: string[]) => api.put<MyReview>("/api/verification/declarations", { former_names, directors }),
  appeal: (statement: string) => api.post<MyReview>("/api/verification/appeal", { statement }),
  summary: (businessId: number) => api.get<Labels & { badge: string }>(`/api/businesses/${businessId}/verification-summary`),
  view: (businessId: number) => api.get<ReviewView>(`${admin}/${businessId}/checks`),
  manual: (businessId: number, code: string, body: ManualCheckInput) => api.post<Check>(`${admin}/${businessId}/checks/${code}`, body),
  override: (businessId: number, checkId: number, reason: string) => api.post<Check>(`${admin}/${businessId}/checks/${checkId}/override`, { reason }),
  correct: (documentId: number, field: string, value: string) => api.post(`/api/admin/documents/${documentId}/corrections`, { field, value }),
  decideAppeal: (businessId: number, status: "granted" | "upheld", response: string) => api.post(`${admin}/${businessId}/appeal`, { status, response }),
  complaint: (businessId: number, note: string) => api.post(`${admin}/${businessId}/complaint`, { note }),
  warningLists: () => api.get<WarningLists>("/api/admin/warning-lists"),
  importWarnings: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api.upload<{ added: number; already_present: number; businesses_flagged: number[] }>("/api/admin/warning-lists", fd);
  },
};
