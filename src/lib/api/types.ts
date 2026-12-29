/** Types mirroring the SRS data dictionary (Table 4.3) and REST catalogue (Table 5.2). */

export type Role = "business" | "investor" | "admin";

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

export interface CurrentUser {
  user_id: number;
  email: string;
  role: Role;
  profile_status?: string | null;
  profile_id?: number | null;
  display_name?: string | null;
  is_active?: boolean;
}

export type BusinessType = "startup" | "established";
export type Badge = "verified" | "pending" | "not_verified" | string;
export type Tier = "tier_1" | "tier_2" | "tier_3" | string;

export interface BusinessProfile {
  business_id: number;
  user_id?: number;
  name: string;
  owner_cnic?: string | null; // masked by the backend except for owner/admin
  sector: string;
  year_established: number | null;
  funding_sought: number | null;
  business_type: BusinessType;
  description?: string | null;
  location?: string | null;
  owner_name?: string | null;
  registration_number?: string | null;
  stage?: string | null;
  trust_score: number | null;
  badge: Badge | null;
  tier: Tier | null;
  average_rating?: number | null;
  review_count?: number | null;
  updated_at?: string | null;
  /** Admin verification queue only: the oldest undecided upload. */
  waiting_since?: string | null;
}

export type BusinessProfileInput = Pick<
  BusinessProfile,
  "name" | "sector" | "year_established" | "funding_sought" | "business_type"
> & { owner_cnic: string; description?: string; city?: string; owner_name?: string; registration_number?: string };

export interface FinancialRecord {
  record_id?: number;
  year: number;
  revenue: number | null;
  profit_margin: number | null;
  growth_rate: number | null;
  future_valuation: number | null;
  customers: number | null;
  prior_funding: number | null;
  monthly_expenses: number | null;
  cash_balance: number | null;
}

export interface ProfileVersion {
  version_id: number;
  version_number: number | null;
  saved_at: string;
  changed_fields: string[] | null;
  snapshot: Record<string, unknown> | null;
}

export type Visibility = "verified_businesses" | "hidden" | string;

export interface InvestorProfile {
  portfolio?: PortfolioEntry[];
  investor_id: number;
  user_id?: number;
  display_name: string;
  organization?: string | null;
  interest_text?: string | null;
  sectors: string[];
  stages: string[];
  ticket_min: number | null;
  ticket_max: number | null;
  visibility: Visibility;
  bio?: string | null;
}

export type InvestorProfileInput = Omit<InvestorProfile, "investor_id" | "user_id" | "portfolio">;

export interface PortfolioEntry {
  entry_id: number;
  company: string;
  sector?: string | null;
  amount: number | null;
  roi: number | null;
  year?: number | null;
}

export type DocType = "registration" | "tax" | "cnic" | "income_tax" | "bank" | "address" | "activity" | "cnic_back";
export type DocumentStatus =
  | "uploaded"
  | "processing"
  | "passed"
  | "failed"
  | "needs_review"
  | "unreadable"
  | "approved"
  | "rejected"
  | string;

export interface VerificationDocument {
  document_id: number;
  doc_type: DocType;
  status: DocumentStatus;
  similarity: number | null;
  rules_passed: number | null;
  rules_total?: number | null;
  uploaded_at: string;
  original_filename?: string | null;
  checks?: { name: string; passed: boolean; detail?: string | null }[];
  message?: string | null;
}

export type DocumentVerificationStatus = "pending" | "processing" | "under_review" | "verified" | "rejected" | "resubmission_required";

export interface FieldComparison {
  field: string;
  profile_value: string | null;
  document_value: string | null;
  similarity: number | null;
  result: "match" | "mismatch" | "missing" | "unreadable" | "needs review";
}

export interface DocumentState {
  stage: "queued" | "reading" | "completed" | "partial" | "unreadable" | "failed";
  delayed: boolean;
  review_state: "not_started" | "matched_automatically" | "awaiting_admin" | "action_required" | "approved" | "rejected" | "resubmission_required";
  waiting_on: "system" | "owner" | "admin" | null;
  counts_toward_score: boolean;
  comparison: FieldComparison[];
}

export interface ScoreExplanation {
  score: number;
  calculated_at: string;
  readable: number | null;
  factors: { key: string; label: string; value: number | null; weight: number; points: number | null }[];
  documents: { doc_type: DocType; label: string; uploaded: boolean; readable: boolean; similarities: Record<string, number>; rules: Record<string, boolean> }[];
  threshold: number;
  required_readable: number;
  held_for_review: boolean;
  formula: string;
  badge: Badge;
}

export interface SectionDocument extends Partial<DocumentState> {
  document_id: number;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  uploaded_at: string;
  message: string | null;
  verification_status: DocumentVerificationStatus;
  review_reason: string | null;
  extracted: Record<string, string>;
  findings: { code: string; message: string }[];
  removable: boolean;
}

export interface VerificationSection {
  key: string;
  title: string;
  requirement: string;
  description: string;
  items: { doc_type: DocType; label: string; document: SectionDocument | null }[];
}

export interface DocumentEvent {
  id: number;
  doc_type: DocType;
  filename: string;
  status: string;
  reason: string | null;
  created_at: string;
}

export interface VerificationStatus {
  business_name?: string;
  assessment?: ScoreExplanation | null;
  score_history?: { score: number; badge: Badge; source: string; reason: string | null; created_at: string }[];
  sections?: VerificationSection[];
  ntn_number?: string | null;
  business_address?: string | null;
  income_tax_exception?: string | null;
  under_review?: boolean;
  trust_score: number | null;
  badge: Badge | null;
  documents: VerificationDocument[];
  missing?: string[];
}

export interface Recommendation {
  business_id: number;
  name?: string;
  sector?: string;
  score: number;
  tier: Tier | null;
  trust_score: number | null;
  badge?: Badge | null;
  sector_sim?: number | null;
  stage_match?: number | null;
  amount_compat?: number | null;
  average_rating?: number | null;
  explanation?: string[] | string | null;
  stage?: string | null;
  funding_sought?: number | null;
  latest_year?: number | null;
  latest_revenue?: number | null;
  latest_growth_rate?: number | null;
  rating_count?: number | null;
  /** Investor feedback for this recommendation (saved or dismissed). */
  feedback?: "saved" | "dismissed" | null;
}

export interface SearchResult {
  business_id: number;
  name: string;
  sector: string;
  tier: Tier | null;
  badge: Badge | null;
  trust_score: number | null;
  revenue?: number | null;
  growth_rate?: number | null;
  funding_sought?: number | null;
  average_rating?: number | null;
  tier_score?: number | null;
  rank_position?: number | null;
}

export interface SearchParams {
  q?: string;
  sector?: string;
  tier?: string;
  verified?: "verified" | "pending" | "not_verified";
  min_revenue?: number;
  max_revenue?: number;
  min_growth?: number;
  sort?: string;
  order?: "asc" | "desc";
  page?: number;
  size?: number;
}

export interface Conversation {
  conv_id: number;
  counterpart_id?: number;
  counterpart_name?: string | null;
  counterpart_role?: Role | null;
  last_message?: string | null;
  last_message_at?: string | null;
  unread_count?: number;
  created_at: string;
  /** The other party's chat public key; null until they set up secure chat. */
  peer_key?: string | null;
}

export interface Message {
  /** End-to-end encrypted content; `body` is only present on messages sent before end-to-end encryption. */
  e2e?: import("@/lib/e2e").Envelope | null;
  msg_id: number;
  conv_id?: number;
  sender_id: number;
  /** Backend decrypts at the service boundary for participants; field name follows API-18/19. */
  ciphertext?: string;
  body?: string;
  sent_at: string;
  read_flag?: boolean;
}

export interface Notification {
  notification_id: number;
  type: string;
  title: string;
  body?: string | null;
  link?: string | null;
  read: boolean;
  created_at: string;
}

export interface BusinessAnalytics {
  success_prob: number | null;
  risk: string | null;
  expected_roi: number | null;
  expected_roi_basis?: string | null;
  runway_note?: string | null;
  model_synthetic?: boolean;
  model_test_roc_auc?: number | null;
  disclaimer?: string | null;
  health_score: number | null;
  runway: number | null;
  business_type?: BusinessType | null;
  runway_warning?: boolean;
  runway_warning_months?: number | null;
  burn_rate?: number | null;
  model_version?: string | null;
  model_trained_on?: string | null;
  contributions?: PredictionContribution[];
  insufficient_data?: boolean;
  reasons?: string[];
  computed_at?: string | null;
}

export interface BackgroundJobSummary {
  id: number;
  kind: string;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  attempts: number;
  max_attempts: number;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface PredictionContribution {
  feature: string;
  label: string;
  effect: number;
}

export interface PredictionRecord {
  id: number;
  computed_at: string;
  success_prob: number | null;
  risk: string | null;
  health_score: number | null;
  model_version: string | null;
}

export interface ModelResult {
  version: string;
  name: string;
  model_status: "production" | "experimental";
  outcome: string;
  population: string;
  limitations: string[];
  status: "ok" | "unavailable" | "failed";
  probability: number | null;
  threshold: number | null;
  result: string | null;
  reason: string | null;
  inputs: Record<string, string | number | null>;
  missing: string[];
  defaulted: string[];
  warnings: string[];
  factors: { feature: string; label: string; effect: number }[];
  evaluation: { roc_auc?: number | null; f1?: number | null; synthetic?: boolean | null };
  predicted_at: string | null;
  error_type?: string;
}

export interface Assessment {
  id?: number;
  computed_at?: string;
  business_id: number;
  status: "ok" | "insufficient_data";
  message?: string;
  v1: ModelResult;
  v2: ModelResult;
  compatibility: { level: "full" | "partial" | "incompatible"; reasons: string[] };
  agreement: "agree" | "disagree" | "not_comparable" | "insufficient_input";
  probability_comparison: { shown: boolean; v1: number | null; v2: number | null; difference: number | null; reason: string | null };
  final: { status: string; explanation: string; primary_model: string; primary_result: string | null };
  data: { shared_inputs: string[]; v1_only: string[]; v2_only: string[] };
  disclaimer: string;
}

export interface V3Figure {
  value: number;
  previous: number;
  page: number;
  line: string;
  confidence: "medium" | "low";
}

export interface V3Assessment {
  id: number;
  computed_at: string;
  business_credibility: {
    anomaly: { status: "typical" | "unusual" | "not_assessed" | "model_unavailable"; reason?: string; missing: string[] };
    regulatory: string;
    fraud: string;
    declared_vs_statement: { to_check: { code: string; message: string }[] };
  };
  funding_potential: { status: string; explanation: string };
  document_reliability: {
    status: "not_assessed" | "partial" | "read";
    summary: string;
    statement: null | { status: string; filename: string; fiscal_year: number; figures: Record<string, V3Figure> };
  };
  overall: {
    category: "strong_evidence" | "promising_needs_verification" | "insufficient_evidence" | "elevated_risk" | "unable_to_assess";
    label: string;
    explanation: string;
    confidence: "medium" | "low";
    strengths: string[];
    risks: string[];
    missing: string[];
  };
  disclaimer: string;
}

export interface V3Record {
  id: number;
  computed_at: string;
  label: string;
  confidence: string;
  statement: string | null;
}

export interface AssessmentRecord {
  id: number;
  business_id: number;
  computed_at: string;
  v1_probability: number | null;
  v2_probability: number | null;
  v2_status: string;
  compatibility: string;
  agreement: string;
  final_status: string;
  result: Assessment;
}

export interface ModelRegistry {
  primary: string;
  serving_analytics: string;
  compatibility: Assessment["compatibility"];
  models: {
    version: string;
    name: string;
    status: string;
    outcome_text: string;
    population_text: string;
    limitations: string[];
    file_present: boolean;
    file_unchanged: boolean;
    dataset: string | null;
    features: string[] | null;
    trained_at: string | null;
    test: { roc_auc?: number; f1?: number } | null;
  }[];
}

export interface ChartSeries {
  labels: (string | number)[];
  datasets: { label: string; data: (number | null)[] }[];
  unit?: string | null;
}

export interface Review {
  review_id: number;
  business_id: number;
  investor_id?: number;
  investor_name?: string | null;
  stars: number;
  text: string;
  status: "pending" | "approved" | "rejected";
  created_at: string;
}

export interface BusinessReviews {
  average: number | null;
  count?: number;
  reviews: Review[];
  my_rating?: number | null;
}

export interface AssistantAnswer {
  answer: string;
  disclaimer: string;
}

export interface AssistantConversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface AssistantMessage {
  id: number;
  role: "user" | "assistant";
  status: "pending" | "complete" | "failed";
  content: string;
  /** "model" = written by the language model; "records" = a direct lookup, no model; "platform" = the fallback. */
  source: "model" | "platform" | "records" | null;
  notice: string | null;
  data_used: string[];
  created_at: string;
  completed_at: string | null;
}

export interface RankingFactor {
  key: string;
  label: string;
  weight: number;
  effective_weight: number;
  value: number | null;
  points: number;
  headroom: number;
  available: boolean;
}

export interface TierDetail {
  business_id: number;
  tier: string | null;
  badge: Badge;
  score: number | null;
  position: number | null;
  sector_position: number | null;
  total_ranked: number;
  eligibility: string;
  description: string | null;
  breakdown: RankingFactor[];
  missing: string[];
  reasons: string[];
  years_of_data: number;
  thresholds: { tier_1: number; tier_1_years: number; tier_2: number; min_years: number };
  history: { tier: string | null; score: number | null; previous_tier: string | null; trigger: string | null; computed_at: string }[];
  next_tier?: { tier: string; required_score: number; score_gap: number; required_years: number; years_gap: number } | null;
  suggestions?: { factor: string; possible_gain: number; advice: string }[];
}

export interface RankingRow {
  business_id: number;
  name: string;
  sector: string;
  city: string | null;
  business_type: string;
  tier: string;
  score: number;
  trust_score: number | null;
  average_rating: number | null;
  rating_count: number;
  position: number;
  sector_position: number;
}

export interface AdminUser {
  user_id: number;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface AdminVerification {
  business_id: number;
  business_name: string;
  trust_score: number | null;
  badge: Badge | null;
  documents: VerificationDocument[];
  submitted_at?: string | null;
}

export interface FraudAlert {
  alert_id: number;
  business_id?: number | null;
  user_id?: number | null;
  type: string;
  severity: "low" | "medium" | "high" | string;
  description: string;
  status: string;
  created_at: string;
  resolution_reason?: string | null;
}

export interface ModerationItem {
  id: number;
  kind: "review" | "report" | string;
  status: string;
  content: string;
  stars?: number | null;
  business_id?: number | null;
  business_name?: string | null;
  author?: string | null;
  created_at: string;
}

export interface AuditLog {
  id: number | string;
  actor_id: number | null;
  action: string;
  entity?: string | null;
  entity_id?: string | number | null;
  target?: string | null;
  reason?: string | null;
  details?: unknown;
  timestamp: string;
}

export interface PlatformAnalytics {
  period_days?: number;
  user_growth: { total: Record<string, number>; new_in_period: Record<string, number> } | null;
  match_conversion: { matched_pairs: number; conversations_total: number; conversations_in_period: number; rate: number | null } | null;
  verification_throughput: {
    documents_uploaded: number;
    documents_processed: number;
    businesses_verified_in_period: number;
    badges: Record<string, number>;
  } | null;
  moderation?: { pending_reviews: number; open_alerts: number } | null;
}

export interface Introduction {
  id: number;
  investor_id: number;
  investor_name: string | null;
  business_id: number;
  business_name: string | null;
  status: "pending" | "accepted" | "declined" | string;
  note: string | null;
  created_at: string;
}
