/**
 * Adapters from backend response shapes (backend/app/**: business_out, investor_out, review_out, ...)
 * to the frontend's canonical types. They accept both the backend "id" naming and the SRS
 * "<entity>_id" naming so the UI keeps working if either side is adjusted.
 */
import type * as T from "./types";

type Raw = Record<string, unknown>;

const num = (v: unknown): number | null => {
  if (typeof v === "number" && Number.isFinite(v)) return v;
  if (typeof v === "string" && v.trim() !== "" && Number.isFinite(Number(v))) return Number(v);
  return null;
};
const str = (v: unknown): string | null => (typeof v === "string" ? v : v === null || v === undefined ? null : String(v));
const id = (r: Raw, ...keys: string[]): number => {
  for (const k of keys) {
    const n = num(r[k]);
    if (n !== null) return n;
  }
  return 0;
};

export function adaptBusiness(r: Raw): T.BusinessProfile {
  return {
    business_id: id(r, "business_id", "id"),
    user_id: num(r.user_id) ?? undefined,
    name: str(r.name) ?? "",
    owner_cnic: str(r.owner_cnic),
    sector: str(r.sector) ?? "",
    year_established: num(r.year_established),
    funding_sought: num(r.funding_sought),
    business_type: (str(r.business_type) as T.BusinessType) ?? "startup",
    description: str(r.description),
    location: str(r.city ?? r.location),
    owner_name: str(r.owner_name),
    registration_number: str(r.registration_number),
    trust_score: num(r.trust_score),
    badge: (str(r.badge) as T.Badge) ?? null,
    tier: str(r.tier),
    average_rating: num(r.average_rating),
    review_count: num(r.rating_count ?? r.review_count),
    updated_at: str(r.updated_at),
    ...(str(r.waiting_since) ? { waiting_since: str(r.waiting_since) } : {}),
  };
}

export function adaptSearchResult(r: Raw): T.SearchResult {
  const b = adaptBusiness(r);
  return {
    business_id: b.business_id,
    name: b.name,
    sector: b.sector,
    tier: b.tier,
    badge: b.badge,
    trust_score: b.trust_score,
    revenue: num(r.latest_revenue ?? r.revenue),
    growth_rate: num(r.latest_growth_rate ?? r.growth_rate),
    funding_sought: b.funding_sought,
    average_rating: b.average_rating,
    tier_score: num(r.tier_score),
    rank_position: num(r.rank_position),
  };
}

export function adaptFinancial(r: Raw): T.FinancialRecord {
  return {
    record_id: num(r.record_id ?? r.id) ?? undefined,
    year: num(r.year) ?? 0,
    revenue: num(r.revenue),
    profit_margin: num(r.profit_margin),
    growth_rate: num(r.growth_rate),
    future_valuation: num(r.future_valuation),
    customers: num(r.customers),
    prior_funding: num(r.prior_funding),
    monthly_expenses: num(r.monthly_expenses),
    cash_balance: num(r.cash_balance),
  };
}

export function adaptVersion(r: Raw): T.ProfileVersion {
  return {
    version_id: id(r, "version_id", "id"),
    version_number: num(r.version_number),
    saved_at: str(r.saved_at) ?? "",
    changed_fields: Array.isArray(r.changed_fields) ? (r.changed_fields as string[]) : null,
    snapshot: (r.snapshot as Record<string, unknown>) ?? null,
  };
}

export function adaptInvestor(r: Raw): T.InvestorProfile {
  return {
    investor_id: id(r, "investor_id", "id"),
    user_id: num(r.user_id) ?? undefined,
    display_name: str(r.display_name) ?? "",
    organization: str(r.organization),
    sectors: Array.isArray(r.sectors) ? (r.sectors as string[]) : [],
    stages: Array.isArray(r.stages) ? (r.stages as string[]) : [],
    ticket_min: num(r.ticket_min),
    ticket_max: num(r.ticket_max),
    visibility: str(r.visibility) ?? "verified_businesses",
    bio: str(r.bio),
    interest_text: str(r.interest_text),
    portfolio: Array.isArray(r.portfolio) ? (r.portfolio as Raw[]).map(adaptPortfolio) : [],
  };
}

export function adaptPortfolio(r: Raw): T.PortfolioEntry {
  return { entry_id: id(r, "entry_id", "id"), company: str(r.company) ?? "", sector: str(r.sector), amount: num(r.amount), roi: num(r.roi), year: num(r.year) };
}

export function adaptVerificationDoc(r: Raw): T.VerificationDocument {
  return {
    document_id: id(r, "document_id", "id"),
    doc_type: str(r.doc_type) as T.DocType,
    status: str(r.status) ?? "uploaded",
    similarity: num(r.similarity),
    rules_passed: num(r.rules_passed),
    rules_total: num(r.rules_total),
    uploaded_at: str(r.uploaded_at) ?? "",
    original_filename: str(r.original_filename),
    message: str(r.message ?? r.status_message),
    checks: Array.isArray(r.checks) ? (r.checks as T.VerificationDocument["checks"]) : undefined,
  };
}

export function adaptVerificationStatus(r: Raw): T.VerificationStatus {
  return {
    under_review: r.under_review === true,
    sections: Array.isArray(r.sections) ? (r.sections as T.VerificationSection[]) : [],
    ntn_number: str(r.ntn_number),
    business_address: str(r.business_address),
    income_tax_exception: str(r.income_tax_exception),
    trust_score: num(r.trust_score),
    badge: (str(r.badge) as T.Badge) ?? null,
    documents: Array.isArray(r.documents) ? (r.documents as Raw[]).map(adaptVerificationDoc) : [],
    missing: Array.isArray(r.missing) ? (r.missing as string[]) : [],
  };
}

export function adaptRecommendation(r: Raw): T.Recommendation {
  return {
    business_id: id(r, "business_id", "id"),
    name: str(r.name) ?? undefined,
    sector: str(r.sector) ?? undefined,
    score: num(r.score) ?? 0,
    tier: str(r.tier),
    trust_score: num(r.trust_score),
    badge: (str(r.badge) as T.Badge) ?? null,
    sector_sim: num(r.sector_sim),
    stage_match: num(r.stage_match),
    amount_compat: num(r.amount_compat),
    average_rating: num(r.average_rating),
    explanation: Array.isArray(r.explanation) ? (r.explanation as string[]) : str(r.explanation),
    feedback: r.feedback === "saved" || r.feedback === "dismissed" ? r.feedback : null,
    stage: str(r.stage),
    funding_sought: num(r.funding_sought),
    latest_year: num(r.latest_year),
    latest_revenue: num(r.latest_revenue),
    latest_growth_rate: num(r.latest_growth_rate),
    rating_count: num(r.rating_count),
  };
}

export function adaptConversation(r: Raw): T.Conversation {
  // Backend sends counterpart as {user_id, name, role, profile_id}.
  const other = (r.counterpart && typeof r.counterpart === "object" ? r.counterpart : {}) as Raw;
  return {
    conv_id: id(r, "conv_id", "id"),
    counterpart_id: num(other.user_id) ?? undefined,
    counterpart_name: str(r.counterpart_name ?? other.name),
    counterpart_role: (str(other.role) as T.Role | null) ?? null,
    peer_key: str(r.peer_key),
    last_message: str(r.last_message),
    last_message_at: str(r.last_message_at),
    unread_count: num(r.unread_count ?? r.unread) ?? 0,
    created_at: str(r.created_at) ?? "",
  };
}

export function adaptNotification(r: Raw): T.Notification {
  return {
    notification_id: id(r, "notification_id", "id"),
    type: str(r.type) ?? "",
    title: str(r.title) ?? "",
    body: str(r.body),
    link: str(r.link),
    read: Boolean(r.read ?? r.is_read),
    created_at: str(r.created_at) ?? "",
  };
}

export function adaptReview(r: Raw): T.Review {
  return {
    review_id: id(r, "review_id", "id"),
    business_id: id(r, "business_id"),
    investor_id: num(r.investor_id) ?? undefined,
    investor_name: str(r.investor_name),
    stars: num(r.stars) ?? 0,
    text: str(r.text) ?? "",
    status: (str(r.status) as T.Review["status"]) ?? "approved",
    created_at: str(r.created_at) ?? "",
  };
}

export function adaptBusinessReviews(r: Raw): T.BusinessReviews {
  const list = (Array.isArray(r.reviews) ? r.reviews : Array.isArray(r.items) ? r.items : []) as Raw[];
  return {
    average: num(r.average),
    count: num(r.rating_count ?? r.count ?? r.total) ?? list.length,
    reviews: list.map(adaptReview),
    my_rating: num(r.my_rating),
  };
}

export function adaptAnalytics(r: Raw): T.BusinessAnalytics {
  const model = (r.model ?? {}) as Raw;
  const roi = r.expected_roi;
  return {
    success_prob: num(r.success_prob),
    risk: str(r.risk),
    expected_roi: num(roi),
    expected_roi_basis: str(r.expected_roi_basis),
    health_score: num(r.health_score),
    runway: num(r.runway),
    runway_note: str(r.runway_note),
    burn_rate: num(r.burn_rate),
    business_type: (str(r.business_type) as T.BusinessType | null) ?? null,
    runway_warning: r.runway_warning === true,
    runway_warning_months: num(r.runway_warning_months),
    model_version: str(model.version ?? r.model_version),
    model_synthetic: model.synthetic === true,
    model_test_roc_auc: num(model.test_roc_auc),
    model_trained_on: str(model.trained_on),
    contributions: Array.isArray(r.contributions) ? (r.contributions as T.PredictionContribution[]) : [],
    computed_at: str(r.computed_at),
    insufficient_data: r.status === "insufficient_data" || r.insufficient_data === true,
    reasons: [str(r.message), str(model.reason)].filter((x): x is string => !!x),
    disclaimer: str(r.disclaimer),
  };
}

/** Backend chart_data: {type, series:[{name, points:[{x,y}]}], empty} -> ChartSeries. */
export function adaptChart(r: Raw): T.ChartSeries {
  if (Array.isArray(r.labels) && Array.isArray(r.datasets)) return r as unknown as T.ChartSeries;
  const series = (Array.isArray(r.series) ? r.series : []) as Raw[];
  const labels = Array.from(
    new Set(series.flatMap((s) => ((s.points as Raw[]) ?? []).map((p) => p.x as string | number))),
  ).sort((a, b) => Number(a) - Number(b));
  return {
    labels,
    datasets: series.map((s) => {
      const pts = new Map(((s.points as Raw[]) ?? []).map((p) => [String(p.x), num(p.y)]));
      return { label: str(s.name) ?? "", data: labels.map((l) => pts.get(String(l)) ?? null) };
    }),
  };
}

export function adaptAdminUser(r: Raw): T.AdminUser {
  return {
    user_id: id(r, "user_id", "id"),
    email: str(r.email) ?? "",
    role: str(r.role) as T.Role,
    is_active: Boolean(r.is_active),
    created_at: str(r.created_at) ?? "",
    last_login_at: str(r.last_login_at),
  };
}

export function adaptAlert(r: Raw): T.FraudAlert {
  const metric = str(r.metric ?? r.type) ?? "anomaly";
  const parts = [str(r.description)];
  if (!parts[0]) {
    const v = num(r.value);
    const z = num(r.zscore);
    parts[0] = `${metric.replace(/_/g, " ")}${v !== null ? ` = ${v.toLocaleString("en-PK")}` : ""}${z !== null ? ` (z-score ${z.toFixed(2)})` : ""}`;
  }
  return {
    alert_id: id(r, "alert_id", "id"),
    business_id: num(r.business_id),
    type: metric,
    severity: str(r.severity) ?? "medium",
    description: parts[0] ?? "",
    status: str(r.status) ?? "open",
    created_at: str(r.created_at) ?? "",
    resolution_reason: str(r.resolution_reason),
  };
}

export function adaptModeration(r: Raw): T.ModerationItem {
  return {
    id: id(r, "id", "review_id"),
    kind: str(r.kind) ?? "review",
    status: str(r.status) ?? "pending",
    content: str(r.content ?? r.text) ?? "",
    stars: num(r.stars),
    business_id: num(r.business_id),
    business_name: str(r.business_name),
    author: str(r.author ?? r.investor_name),
    created_at: str(r.created_at) ?? "",
  };
}

export function adaptAudit(r: Raw): T.AuditLog {
  const details = (r.details ?? null) as Raw | null;
  return {
    id: (r.id as number | string) ?? "",
    actor_id: num(r.actor_id),
    action: str(r.action) ?? "",
    entity: str(r.entity),
    entity_id: (r.entity_id as string | number | null) ?? null,
    target: str(r.target),
    reason: str(r.reason ?? (details && typeof details === "object" ? details.reason : null)),
    details,
    timestamp: str(r.timestamp ?? r.created_at) ?? "",
  };
}

export function adaptPlatformAnalytics(r: Raw): T.PlatformAnalytics {
  return r as unknown as T.PlatformAnalytics;
}

/** Map a list or paginated envelope through an adapter. */
export function mapPage<X>(data: unknown, fn: (r: Raw) => X, page = 1, size = 20): T.Paginated<X> {
  if (Array.isArray(data)) return { items: data.map((d) => fn(d as Raw)), total: data.length, page, size };
  const d = (data ?? {}) as Raw;
  const items = (Array.isArray(d.items) ? d.items : Array.isArray(d.results) ? d.results : []) as Raw[];
  return {
    items: items.map(fn),
    total: num(d.total ?? d.count) ?? items.length,
    page: num(d.page) ?? page,
    size: num(d.size) ?? size,
  };
}
