import { api, type QueryValue } from "./client";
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
  chart: async (id: number | string, type: "revenue" | "profit" | "burn") =>
    A.adaptChart(await api.get<Raw>(`/api/businesses/${id}/charts/${type}`)),
  fundabilityReport: () => api.blob("/api/businesses/me/fundability-report"),
  reviews: async (id: number | string) => A.adaptBusinessReviews(await api.get<Raw>(`/api/businesses/${id}/reviews`, { size: 50 })),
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
  upload: (doc_type: T.DocType, file: File) => {
    const fd = new FormData();
    fd.append("doc_type", doc_type);
    fd.append("file", file);
    return api.upload<{ document_id: number; status: string }>("/api/documents", fd);
  },
};

export const recommendationApi = {
  list: async (page = 1, size = 20) => A.mapPage(await api.get<unknown>("/api/recommendations", { page, size }), A.adaptRecommendation, page, size),
};

export const searchApi = {
  search: async (p: T.SearchParams): Promise<T.Paginated<T.SearchResult>> =>
    A.mapPage(await api.get<unknown>("/api/search", { ...(p as Q), type: "businesses" }), A.adaptSearchResult, p.page ?? 1, p.size ?? 20),
};

export const messagingApi = {
  conversations: async () => A.mapPage(await api.get<unknown>("/api/conversations"), A.adaptConversation, 1, 100),
  open: (counterpart_id: number) => api.post<{ conv_id: number }>("/api/conversations", { counterpart_id }),
  messages: async (convId: number | string) => toPage((await api.get<{ items: T.Message[] } | T.Message[]>(`/api/conversations/${convId}/messages`, { limit: 200 })) as T.Message[] | T.Paginated<T.Message>),
  send: (convId: number | string, body: string) => api.post<T.Message>(`/api/conversations/${convId}/messages`, { body }),
  markRead: (convId: number | string) => api.post<void>(`/api/conversations/${convId}/read`),
  introductions: async () => A.mapPage(await api.get<unknown>("/api/introductions"), (r) => r as unknown as T.Introduction, 1, 100),
  requestIntroduction: (business_id: number, note?: string) => api.post<T.Introduction>("/api/introductions", { business_id, note }),
  respondIntroduction: (id: number, decision: "accept" | "decline") =>
    api.post<T.Introduction>(`/api/introductions/${id}/respond`, { decision }),
};

export const notificationApi = {
  list: async (page = 1, size = 20) => A.mapPage(await api.get<unknown>("/api/notifications", { page, size }), A.adaptNotification, page, size),
  unreadCount: () => api.get<{ unread: number } | { count: number }>("/api/notifications/unread-count"),
  markRead: (id: number) => api.post<void>(`/api/notifications/${id}/read`),
  markAllRead: () => api.post<void>("/api/notifications/read-all"),
};

export const assistantApi = {
  ask: (question: string) => api.post<T.AssistantAnswer>("/api/assistant/ask", { question }),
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
  override: (businessId: number, decision: "approve" | "reject", reason: string) =>
    api.post<{ badge: string; trust_score: number | null }>(`/api/admin/verifications/${businessId}/override`, { decision, reason }),
  alerts: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/alerts", q), A.adaptAlert, Number(q.page ?? 1), Number(q.size ?? 20)),
  updateAlert: (id: number, status: "dismissed" | "confirmed", reason: string) =>
    api.patch<Raw>(`/api/admin/alerts/${id}`, { status, reason }),
  moderation: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/moderation", q), A.adaptModeration, Number(q.page ?? 1), Number(q.size ?? 20)),
  moderate: (id: number, action: "approve" | "reject" | "remove", reason: string) =>
    api.patch<Raw>(`/api/admin/moderation/${id}`, { action, reason }),
  auditLogs: async (q: Q) => A.mapPage(await api.get<unknown>("/api/admin/audit-logs", q), A.adaptAudit, Number(q.page ?? 1), Number(q.size ?? 50)),
  analytics: async (periodDays: number) => A.adaptPlatformAnalytics(await api.get<Raw>("/api/admin/analytics", { period: periodDays })),
};
