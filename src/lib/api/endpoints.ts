import type { CategoryObservation, CodeObservation } from "@/components/verification/observations";
import type { Envelope, StoredChatKey } from "@/lib/e2e";
import { API_BASE_URL, api, type QueryValue, apiRequest } from "./client";
import { progressFetch } from "./upload-progress";
import type * as T from "./types";
import * as A from "./adapters";

type Q = Record<string, QueryValue>;
type Raw = Record<string, unknown>;

/** Normalises a list response that may be either a bare array or a paginated envelope. */
export function toPage<X>(data: X[] | T.Paginated<X> | null | undefined, page = 1, size = 20): T.Paginated<X> {
  if (!data) return { items: [], total: 0, page, size };
  if (Array.isArray(data)) return { items: data, total: data.length, page, size };
  return data;
}

type SearchResponse = T.Paginated<T.SearchResult> | { count: number; results: T.SearchResult[] };

/** Accepts the contract envelope {items,total,page,size} or SRS API-15 shape {count, results}. */
export function normaliseSearch(d: SearchResponse, page: number, size: number): T.Paginated<T.SearchResult> {
  if ("items" in d) return d;
  return { items: d.results ?? [], total: d.count ?? 0, page, size };
}

/** Reason code and note required for every verification decision. */
type DecisionBody = { reason_code: string; reason: string; internal_note?: string; document_set?: string; seen_decision?: number };

export const authApi = {
  me: () => api.get<T.CurrentUser>("/api/auth/me"),
  login: (email: string, password: string) =>
    api.post<{ role: T.Role; expires_in?: number }>("/api/auth/login", { email, password }),
  register: (email: string, password: string, role: Exclude<T.Role, "admin">) =>
    api.post<{ user_id: number; role: T.Role }>("/api/auth/register", { email, password, role }),
  logout: () => api.post<void>("/api/auth/logout"),
  forgotPassword: (email: string) => api.post<{ message: string }>("/api/auth/forgot-password", { email }),
  resetPassword: (token: string, new_password: string) =>
    api.post<{ message: string }>("/api/auth/reset-password", { token, new_password }),
  changePassword: (current_password: string, new_password: string) =>
    api.post<{ message: string }>("/api/auth/change-password", { current_password, new_password }),
};

export const businessApi = {
  me: async () => A.adaptBusiness(await api.get<Raw>("/api/businesses/me")),
  saveMe: async (input: T.BusinessProfileInput) => A.adaptBusiness(await api.put<Raw>("/api/businesses/me", input)),
  get: async (id: number | string) => A.adaptBusiness(await api.get<Raw>(`/api/businesses/${id}`)),
  /** business_out embeds `financials` for the owner. */
  financials: async () => {
    const d = await api.get<unknown>("/api/businesses/me/financials");
    return A.mapPage(Array.isArray(d) ? d : ((d as Raw).items ?? (d as Raw).financials ?? []), A.adaptFinancial).items;
  },
  businessFinancials: async (id: number | string) => {
    const b = await api.get<Raw>(`/api/businesses/${id}`);
    return Array.isArray(b.financials) ? (b.financials as Raw[]).map(A.adaptFinancial) : [];
  },
  saveFinancial: async (year: number, rec: Omit<T.FinancialRecord, "year" | "record_id">) =>
    A.adaptFinancial(await api.put<Raw>(`/api/businesses/me/financials/${year}`, rec)),
  deleteFinancial: (year: number) => api.delete<void>(`/api/businesses/me/financials/${year}`),
  versions: async () => A.mapPage(await api.get<unknown>("/api/businesses/me/versions"), A.adaptVersion, 1, 100),
  version: async (versionId: number) => A.adaptVersion(await api.get<Raw>(`/api/businesses/me/versions/${versionId}`)),
  analytics: async (id: number | string) => A.adaptAnalytics(await api.get<Raw>(`/api/businesses/${id}/analytics`)),
  chart: async (id: number | string, type: "revenue" | "profit" | "burn" | "growth") =>
    A.adaptChart(await api.get<Raw>(`/api/businesses/${id}/charts/${type}`)),
  predictions: (id: number | string) => api.get<{ items: T.PredictionRecord[] }>(`/api/businesses/${id}/predictions`),
  assessment: (id: number | string) => api.get<T.Assessment>(`/api/businesses/${id}/assessment`),
  assessments: (id: number | string) => api.get<{ items: T.AssessmentRecord[] }>(`/api/businesses/${id}/assessments`),
  v3Assessment: (id: number | string) => api.get<T.V3Assessment>(`/api/businesses/${id}/v3-assessment`),
  v3Upload: (id: number | string, fiscalYear: number, file: File) => {
    const fd = new FormData();
    fd.append("fiscal_year", String(fiscalYear));
    fd.append("file", file);
    return api.upload<T.V3Assessment>(`/api/businesses/${id}/v3-assessment`, fd);
  },
  v3Assessments: (id: number | string) => api.get<{ items: T.V3Record[] }>(`/api/businesses/${id}/v3-assessments`),
  fundabilityReport: () => api.blob("/api/businesses/me/fundability-report"),
  reviews: async (id: number | string) => A.adaptBusinessReviews(await api.get<Raw>(`/api/businesses/${id}/reviews`, { size: 50 })),
  myReviews: (page = 1, size = 20) => api.get<MyReviewsPage>("/api/investors/me/reviews", { page, size }),
  submitReview: (id: number | string, stars: number, text: string) =>
    api.post<{ review_id: number; status: string }>(`/api/businesses/${id}/reviews`, { stars, text }),
};

export const investorApi = {
  me: async () => A.adaptInvestor(await api.get<Raw>("/api/investors/me")),
  saveMe: async (input: T.InvestorProfileInput) => A.adaptInvestor(await api.put<Raw>("/api/investors/me", input)),
  get: async (id: number | string) => A.adaptInvestor(await api.get<Raw>(`/api/investors/${id}`)),
  /** Investor directory via server-side search (type=investors); BR-7 visibility enforced by backend. */
  list: async (q: Q) =>
    A.mapPage(await api.get<unknown>("/api/search", { ...q, type: "investors" }), A.adaptInvestor, Number(q.page ?? 1), Number(q.size ?? 20)),
  portfolio: async () => A.mapPage(await api.get<unknown>("/api/investors/me/portfolio"), A.adaptPortfolio).items,
  addPortfolio: async (e: Omit<T.PortfolioEntry, "entry_id">) => A.adaptPortfolio(await api.post<Raw>("/api/investors/me/portfolio", e)),
  deletePortfolio: (id: number) => api.delete<void>(`/api/investors/me/portfolio/${id}`),
};

export const verificationApi = {
  status: async () => A.adaptVerificationStatus(await api.get<Raw>("/api/verification/status")),
  upload: (doc_type: T.DocType, file: File, onProgress?: (percent: number) => void) => {
    const fd = new FormData();
    fd.append("doc_type", doc_type);
    fd.append("file", file);
    return apiRequest<{ document_id: number; status: string }>("/api/documents", { method: "POST", rawBody: fd, ...(onProgress && { fetchImpl: progressFetch(onProgress) }) });
  },
  saveDetails: async (d: { ntn_number?: string; business_address?: string; income_tax_exception?: string }) =>
    A.adaptVerificationStatus(await api.put<Raw>("/api/verification/details", d)),
  remove: (documentId: number) => api.delete<void>(`/api/documents/${documentId}`),
  /** Read the current documents again, for a stalled or failed run. */
  recompute: () => api.post<unknown>("/api/verification/recompute"),
  history: () => api.get<{ items: T.DocumentEvent[] }>("/api/verification/history"),
  fileUrl: (documentId: number) => `${API_BASE_URL}/api/documents/${documentId}/file`,
};

export const recommendationApi = {
  list: async (page = 1, size = 20, includeDismissed = false, filter: { q?: string; sort?: string; order?: string } = {}) =>
    A.mapPage(await api.get<unknown>("/api/recommendations", { page, size, ...filter, ...(includeDismissed ? { include_dismissed: true } : {}) }), A.adaptRecommendation, page, size),
  setFeedback: (businessId: number, status: "saved" | "dismissed") =>
    api.put<{ business_id: number; status: string }>(`/api/recommendations/${businessId}/feedback`, { status }),
  clearFeedback: (businessId: number) => api.delete<void>(`/api/recommendations/${businessId}/feedback`),
};

export const searchApi = {
  sectors: async () => (await api.get<{ items: string[] }>("/api/sectors")).items,
  search: async (p: T.SearchParams): Promise<T.Paginated<T.SearchResult>> =>
    A.mapPage(await api.get<unknown>("/api/search", { ...(p as Q), type: "businesses" }), A.adaptSearchResult, p.page ?? 1, p.size ?? 20),
};

export const chatKeyApi = {
  mine: () => api.get<({ exists: true } & StoredChatKey) | { exists: false }>("/api/chat-keys/me"),
  save: (key: StoredChatKey) => api.put<{ exists: true }>("/api/chat-keys/me", key),
};

export const messagingApi = {
  conversations: async () => A.mapPage(await api.get<unknown>("/api/conversations"), A.adaptConversation, 1, 100),
  open: (counterpart_id: number) => api.post<{ conv_id: number }>("/api/conversations", { counterpart_id }),
  messages: async (convId: number | string) => toPage((await api.get<{ items: T.Message[] } | T.Message[]>(`/api/conversations/${convId}/messages`, { limit: 200 })) as T.Message[] | T.Paginated<T.Message>),
  send: (convId: number | string, e2e: Envelope) => api.post<T.Message>(`/api/conversations/${convId}/messages`, { e2e }),
  markRead: (convId: number | string) => api.post<void>(`/api/conversations/${convId}/read`),
  introductions: async () => A.mapPage(await api.get<unknown>("/api/introductions"), (r) => r as unknown as T.Introduction, 1, 100),
  requestIntroduction: (business_id: number, note?: string) => api.post<T.Introduction>("/api/introductions", { business_id, note }),
  respondIntroduction: (id: number, decision: "accept" | "decline") =>
    api.post<T.Introduction>(`/api/introductions/${id}/respond`, { decision }),
};

export const notificationApi = {
  list: async (page = 1, size = 20, unreadOnly = false) =>
    A.mapPage(await api.get<unknown>("/api/notifications", unreadOnly ? { page, size, unread_only: true } : { page, size }), A.adaptNotification, page, size),
  unreadCount: () => api.get<{ unread: number } | { count: number }>("/api/notifications/unread-count"),
  markRead: (id: number) => api.post<void>(`/api/notifications/${id}/read`),
  markUnread: (id: number) => api.post<void>(`/api/notifications/${id}/unread`),
  markAllRead: () => api.post<void>("/api/notifications/read-all"),
};

export const assistantApi = {
  ask: (question: string) => api.post<T.AssistantAnswer>("/api/assistant/ask", { question }),
  status: () => api.get<{ available: boolean; provider: string | null; disclaimer: string }>("/api/assistant/status"),
  conversations: () => api.get<{ items: T.AssistantConversation[] }>("/api/assistant/conversations"),
  create: () => api.post<T.AssistantConversation>("/api/assistant/conversations"),
  remove: (id: number) => api.delete<void>(`/api/assistant/conversations/${id}`),
  messages: (id: number) =>
    api.get<{ conversation: T.AssistantConversation; items: T.AssistantMessage[]; disclaimer: string }>(`/api/assistant/conversations/${id}/messages`),
  send: (id: number, question: string) =>
    api.post<{ user_message: T.AssistantMessage; reply: T.AssistantMessage; redacted_question: boolean }>(`/api/assistant/conversations/${id}/messages`, { question }),
  retry: (messageId: number) => api.post<{ reply: T.AssistantMessage }>(`/api/assistant/messages/${messageId}/retry`),
  stop: (messageId: number) => api.post<{ reply: T.AssistantMessage }>(`/api/assistant/messages/${messageId}/stop`),
};

export const rankingApi = {
  detail: (businessId: number | string) => api.get<T.TierDetail>(`/api/businesses/${businessId}/tier`),
  list: (q: { sector?: string; tier?: string; page?: number; size?: number }) =>
    api.get<{ items: T.RankingRow[]; total: number; total_ranked: number; page: number; size: number }>("/api/rankings", q as Q),
};

export const jobsApi = {
  mine: () => api.get<{ items: T.BackgroundJobSummary[] }>("/api/businesses/me/jobs"),
};

export const adminApi = {
  users: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/users", q), A.adaptAdminUser, Number(q.page ?? 1), Number(q.size ?? 20)),
  setUserActive: async (id: number, is_active: boolean, reason: string) =>
    A.adaptAdminUser(await api.patch<Raw>(`/api/admin/users/${id}`, { is_active, reason })),
  verifications: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/verifications", q), A.adaptBusiness, Number(q.page ?? 1), Number(q.size ?? 20)),
  verificationEvidence: async (businessId: number) => {
    const d = await api.get<Raw>(`/api/admin/verifications/${businessId}`);
    return { documents: Array.isArray(d.documents) ? (d.documents as Raw[]).map(A.adaptVerificationDoc) : [] };
  },
  override: (businessId: number, decision: "approve" | "reject", v: DecisionBody) =>
    api.post<{ badge: string; trust_score: number | null }>(`/api/admin/verifications/${businessId}/override`, { decision, ...v }),
  alerts: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/alerts", q), A.adaptAlert, Number(q.page ?? 1), Number(q.size ?? 20)),
  updateAlert: (id: number, status: "dismissed" | "confirmed", reason: string) =>
    api.patch<Raw>(`/api/admin/alerts/${id}`, { status, reason }),
  moderation: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/moderation", q), A.adaptModeration, Number(q.page ?? 1), Number(q.size ?? 20)),
  moderate: (id: number, action: "approve" | "reject" | "remove", reason: string) =>
    api.patch<Raw>(`/api/admin/moderation/${id}`, { action, reason }),
  auditLogs: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/audit-logs", q), A.adaptAudit, Number(q.page ?? 1), Number(q.size ?? 50)),
  analytics: async (periodDays: number) => A.adaptPlatformAnalytics(await api.get<Raw>("/api/admin/analytics", { period: periodDays })),
};

/* ---- Additive: admin evidence detail, document file, time series, background jobs ---- */

export interface AdminOcrResult {
  category?: CategoryObservation | null;
  codes?: CodeObservation | null;
  id: number;
  document_id: number | null;
  ocr_engine: string | null;
  field_similarities: Record<string, number> | null;
  similarity: number | null;
  rules_passed: number | null;
  rules_total: number | null;
  rule_details: unknown;
  extracted?: Record<string, string>;
  findings?: { code: string; message: string }[];
  created_at: string | null;
}
export interface AdminTrustRecord { id: number; score: number | null; badge: string; source: string | null; reason: string | null; created_at: string | null }
export interface AdminEvidenceDetail {
  business?: T.BusinessProfile;
  ntn_number?: string | null;
  income_tax_exception?: string | null;
  documents: T.VerificationDocument[];
  results: AdminOcrResult[];
  trust_history: AdminTrustRecord[];
  fraud_indicators: { indicator: string; severity: string }[];
  /** Latest version of each category, with what is still to be decided. */
  current: ({ document_id: number } & T.DocumentState)[];
  document_set?: string;
  /** Newest decision shown to the reviewer; the server refuses a decision made without seeing a later one. */
  decision_revision?: number;
}
export interface AdminTimeSeries {
  period_days: number;
  bucket: "day" | "week";
  series: Record<string, { period_start: string; count: number }[]>;
  totals: Record<string, number>;
  source: string;
}
export interface AdminJob {
  id: number;
  kind: string;
  business_id: number | null;
  status: string;
  attempts: number;
  max_attempts: number;
  created_at: string;
  updated_at: string;
  finished_at: string | null;
  last_error: string | null;
}
export interface AdminJobPage {
  workers?: { worker_id: string; mode: string; started_at: string; last_seen_at: string; processed: number; alive: boolean }[];
  schedule?: { kind: string; every_seconds: number }[]; items: AdminJob[]; total: number; counts: Record<string, number> }

export const adminExtraApi = {
  /** GET /api/admin/verifications/{id}: documents plus OCR results and trust history. */
  evidenceDetail: async (businessId: number): Promise<AdminEvidenceDetail> => {
    const d = await api.get<Raw>(`/api/admin/verifications/${businessId}`);
    return {
      documents: Array.isArray(d.documents) ? (d.documents as Raw[]).map(A.adaptVerificationDoc) : [],
      current: Array.isArray(d.current) ? (d.current as AdminEvidenceDetail["current"]) : [],
      document_set: (d.document_set as string | null) ?? undefined,
      decision_revision: typeof d.decision_revision === "number" ? d.decision_revision : undefined,
      business: d.business ? A.adaptBusiness(d.business as Raw) : undefined,
      ntn_number: ((d.business as Raw | undefined)?.ntn_number as string | null) ?? null,
      income_tax_exception: (d.income_tax_exception as string | null) ?? null,
      results: Array.isArray(d.results) ? (d.results as AdminOcrResult[]) : [],
      trust_history: Array.isArray(d.trust_history) ? (d.trust_history as AdminTrustRecord[]) : [],
      fraud_indicators: Array.isArray(d.fraud_indicators) ? (d.fraud_indicators as AdminEvidenceDetail["fraud_indicators"]) : [],
    };
  },
  /** GET /api/admin/businesses/{id}/versions: read-only profile history. */
  versions: (businessId: number) =>
    api.get<{ items: { id: number; version_number: number; changed_fields: string[]; saved_at: string; snapshot?: Record<string, unknown> }[] }>(
      `/api/admin/businesses/${businessId}/versions`),
  /** GET /api/admin/documents/{id}/file (audited, SEC-6). */
  documentFile: (documentId: number) => api.blob(`/api/admin/documents/${documentId}/file`),
  reviewDocument: (documentId: number, decision: "approve" | "reject" | "resubmission", v: DecisionBody) =>
    api.post<{ review_status: string; badge: string }>(`/api/admin/documents/${documentId}/review`, { decision, ...v }),
  timeseries: (period: number, bucket: "day" | "week") =>
    api.get<AdminTimeSeries>("/api/admin/analytics/timeseries", { period, bucket }),
  jobs: (q: { status?: string; kind?: string; limit?: number; offset?: number }) =>
    api.get<AdminJobPage>("/api/admin/jobs", q as Q),
  models: () => api.get<T.ModelRegistry>("/api/admin/models"),
  modelComparisons: (status?: string) => api.get<{ items: T.AssessmentRecord[] }>("/api/admin/model-comparisons", { status }),
  retryJob: (jobId: number) => api.post<AdminJob>(`/api/admin/jobs/${jobId}/retry`),
  runJob: (kind: string) => api.post<AdminJob>(`/api/admin/jobs/run/${kind}`),
};

export interface MyReview {
  rating_id: number;
  business_id: number;
  business_name: string | null;
  stars: number;
  review: { id: number; text: string; status: string; created_at: string; moderated_at: string | null } | null;
}
export interface MyReviewsPage { items: MyReview[]; total: number; page: number; size: number }


/* ---- Engagement: interested investors, saved businesses, notification preferences, review reports, compare PDF ---- */

export interface InterestedInvestor {
  investor_id: number;
  display_name: string;
  organization: string | null;
  sectors: string[];
  stages: string[];
  signals: { introduction?: string; conversation_id?: number; rating?: number; saved?: boolean; recommendation_score?: number };
  last_activity_at: string | null;
}
export interface InterestedInvestorsResponse { items: InterestedInvestor[]; total: number; min_score: number; criteria: string[] }
export interface SavedBusiness {
  business_id: number;
  name: string | null;
  sector: string | null;
  tier: T.Tier | null;
  badge: T.Badge | null;
  trust_score: number | null;
  average_rating?: number | null;
  city: string | null;
  funding_sought: number | null;
  saved_at: string | null;
}
export type NotificationType = "introduction" | "message" | "review" | "report" | "verification";
export interface NotificationPreferences {
  types: { type: NotificationType; enabled: boolean; configurable: boolean }[];
  disabled_types: NotificationType[];
}
export interface ReviewReport {
  id: number;
  review_id: number;
  reporter_id: number | null;
  reason: string;
  status: "open" | "upheld" | "dismissed";
  created_at: string;
  resolved_by: number | null;
  resolution_reason: string | null;
  resolved_at: string | null;
  review: { id: number; business_id: number; stars: number; text: string; status: string } | null;
}
export interface ProfileReport {
  id: number;
  reporter_id: number | null;
  target_type: "business" | "investor";
  target_id: number;
  reason: string;
  status: "open" | "upheld" | "dismissed";
  created_at: string;
  resolved_by: number | null;
  resolution_reason: string | null;
  resolved_at: string | null;
}
export interface BatchResult { batch_id: string; succeeded: number[]; failed: { id: number; code: string; message: string }[] }

export const engagementApi = {
  /** Business: investors who contacted, rated, saved, or were recommended above min_score. */
  interestedInvestors: (minScore?: number) =>
    api.get<InterestedInvestorsResponse>("/api/businesses/me/interested-investors", minScore === undefined ? undefined : { min_score: minScore }),
  savedBusinesses: (page = 1, size = 50) => api.get<T.Paginated<SavedBusiness>>("/api/investors/me/saved-businesses", { page, size }),
  saveBusiness: (businessId: number) => api.put<SavedBusiness>(`/api/investors/me/saved-businesses/${businessId}`),
  unsaveBusiness: (businessId: number) => api.delete<void>(`/api/investors/me/saved-businesses/${businessId}`),
  preferences: () => api.get<NotificationPreferences>("/api/notifications/preferences"),
  savePreferences: (disabled_types: NotificationType[]) => api.put<NotificationPreferences>("/api/notifications/preferences", { disabled_types }),
  reportReview: (reviewId: number, reason: string) => api.post<ReviewReport>(`/api/reviews/${reviewId}/report`, { reason }),
  /** Server-generated comparison PDF (2 to 5 businesses). */
  comparePdf: (ids: number[]) => api.blob(`/api/compare/report?${ids.map((i) => `ids=${encodeURIComponent(i)}`).join("&")}`),
};

export const adminReportsApi = {
  profileReports: (q: { status?: string; page?: number; size?: number }) => api.get<T.Paginated<ProfileReport>>("/api/admin/reports", q as Q),
  resolveProfileReport: (id: number, action: "uphold" | "dismiss", reason: string) =>
    api.patch<ProfileReport>(`/api/admin/reports/${id}`, { action, reason }),
  reviewReports: (q: { status?: string; page?: number; size?: number }) => api.get<T.Paginated<ReviewReport>>("/api/admin/review-reports", q as Q),
  resolveReviewReport: (id: number, action: "uphold" | "dismiss", reason: string) =>
    api.patch<ReviewReport>(`/api/admin/review-reports/${id}`, { action, reason }),
  escalate: (businessId: number, v: DecisionBody) =>
    api.post<{ business_id: number; badge: string }>(`/api/admin/verifications/${businessId}/escalate`, v),
  requestReupload: (businessId: number, documentId: number, v: DecisionBody) =>
    api.post<{ business_id: number; document_id: number; badge: string }>(
      `/api/admin/verifications/${businessId}/documents/${documentId}/request-reupload`, v),
};

/** Batch admin actions: each item is applied and audited individually; a reason is required. */
export const adminBatchApi = {
  override: (ids: number[], decision: "approve" | "reject", v: DecisionBody) =>
    api.post<BatchResult>("/api/admin/verifications/batch-override", { ids, decision, ...v }),
  users: (ids: number[], is_active: boolean, reason: string) => api.post<BatchResult>("/api/admin/users/batch", { ids, is_active, reason }),
  alerts: (ids: number[], status: "dismissed" | "confirmed", reason: string) => api.post<BatchResult>("/api/admin/alerts/batch", { ids, status, reason }),
  moderation: (ids: number[], action: "approve" | "reject" | "remove", reason: string) =>
    api.post<BatchResult>("/api/admin/moderation/batch", { ids, action, reason }),
};

/** Toast-friendly summary of a batch result. */
export function batchSummary(r: BatchResult, noun: string): string {
  const ok = `${r.succeeded.length} ${noun}${r.succeeded.length === 1 ? "" : "s"} updated`;
  return r.failed.length ? `${ok}; ${r.failed.length} failed (${r.failed.map((f) => `#${f.id}: ${f.message}`).join("; ")})` : `${ok}.`;
}
