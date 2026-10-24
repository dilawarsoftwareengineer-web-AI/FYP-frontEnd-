// Core Domain Types for Venture Bridge

export type UserRole = "business" | "investor" | "admin";

export type BusinessStage = "idea" | "mvp" | "early" | "growth" | "established";

export type VerificationStatus = "not_submitted" | "pending" | "in_review" | "verified" | "needs_attention" | "rejected";

export type ReviewStatus = "pending" | "published" | "rejected";

export type RiskCategory = "low" | "moderate" | "high";

export type DocumentType = "registration" | "tax" | "identity";

export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  avatar?: string;
  createdAt: Date;
}

export interface BusinessProfile {
  id: string;
  userId: string;
  businessName: string;
  description: string;
  sector: string;
  yearEstablished: number;
  stage: BusinessStage;
  location: string;
  fundingRequirement: number;
  logo?: string;
  verificationStatus: VerificationStatus;
  trustScore: number;
  tier: BusinessTier;
  profileCompleteness: number;
  financials: FinancialYear[];
  documents: VerificationDocument[];
  createdAt: Date;
  updatedAt: Date;
}

export interface InvestorProfile {
  id: string;
  userId: string;
  name: string;
  type: string;
  biography: string;
  preferredSectors: string[];
  preferredStages: BusinessStage[];
  minInvestment: number;
  maxInvestment: number;
  preferredGeography: string[];
  portfolio?: PortfolioEntry[];
  profileCompleteness: number;
  createdAt: Date;
  updatedAt: Date;
}

export interface FinancialYear {
  id: string;
  businessId: string;
  year: number;
  revenue: number;
  profit: number;
  profitMargin: number;
  growthRate: number;
  valuation: number;
  fundingReceived?: number;
}

export interface VerificationDocument {
  id: string;
  businessId: string;
  type: DocumentType;
  fileName: string;
  fileSize: number;
  uploadedAt: Date;
  status: VerificationStatus;
  extractedData?: Record<string, string>;
}

export interface TrustScoreBreakdown {
  documentCompleteness: number;
  documentProfileConsistency: number;
  profileCompleteness: number;
  financialCompleteness: number;
  overall: number;
}

export type BusinessTier = "tier_1" | "tier_2" | "tier_3";

export interface Recommendation {
  id: string;
  businessId: string;
  investorId: string;
  matchScore: number;
  matchBreakdown: MatchBreakdown;
  saved: boolean;
  viewedAt?: Date;
}

export interface MatchBreakdown {
  sectorSimilarity: number;
  stageMatch: number;
  amountCompatibility: number;
}

export interface Conversation {
  id: string;
  businessId: string;
  investorId: string;
  businessName: string;
  investorName: string;
  lastMessage?: string;
  lastMessageAt?: Date;
  unreadCount: number;
  messages: Message[];
}

export interface Message {
  id: string;
  conversationId: string;
  senderId: string;
  senderName: string;
  senderRole: UserRole;
  content: string;
  timestamp: Date;
  read: boolean;
}

export interface Prediction {
  businessId: string;
  fundingSuccessProbability: number;
  riskCategory: RiskCategory;
  expectedROI: number;
  businessHealthScore: number;
  burnRate: number;
  runway: number;
  fundingReadiness: number;
  lastUpdated: Date;
}

export interface FundabilityReport {
  businessId: string;
  generatedAt: Date;
  summaryScore: number;
  financialMetrics: FinancialYear[];
  riskHighlights: string[];
  documentCompleteness: number;
  sectorBenchmark: SectorBenchmark;
  recommendations: string[];
}

export interface SectorBenchmark {
  avgRevenue: number;
  avgGrowthRate: number;
  avgProfitMargin: number;
  successRate: number;
}

export interface Review {
  id: string;
  businessId: string;
  reviewerId: string;
  reviewerName: string;
  reviewerRole: UserRole;
  rating: number;
  text: string;
  status: ReviewStatus;
  createdAt: Date;
}

export interface Notification {
  id: string;
  userId: string;
  type: "message" | "verification" | "match" | "review" | "system";
  title: string;
  message: string;
  read: boolean;
  createdAt: Date;
}

export interface FraudAlert {
  id: string;
  businessId: string;
  businessName: string;
  type: string;
  severity: "low" | "medium" | "high";
  description: string;
  createdAt: Date;
  reviewed: boolean;
}

export interface AdminAuditEvent {
  id: string;
  actorId: string;
  actorName: string;
  action: string;
  entityType: string;
  entityId: string;
  entityName: string;
  status: string;
  timestamp: Date;
  details?: Record<string, unknown>;
}

export interface PortfolioEntry {
  id: string;
  businessName: string;
  sector: string;
  investmentAmount: number;
  roi: number;
  investedAt: Date;
}
