import { Recommendation, MatchBreakdown, BusinessProfile, InvestorProfile } from "@/types/domain";
import { mockBusinesses, mockInvestors } from "@/lib/mock-data";
import { mockStorage } from "@/lib/mock-storage";

export class RecommendationsService {
  static getRecommendationsForInvestor(investorId: string): Recommendation[] {
    const investor = mockInvestors.find((i) => i.id === investorId);
    if (!investor) return [];

    const businesses = mockBusinesses;

    return businesses.map((business) => {
      const matchBreakdown = this.calculateMatchBreakdown(business, investor);
      const matchScore = this.calculateCompositeScore(matchBreakdown);

      return {
        id: `rec-${business.id}-${investorId}`,
        businessId: business.id,
        investorId,
        matchScore,
        matchBreakdown,
        saved: mockStorage.isSavedRecommendation(business.id),
      };
    });
  }

  static calculateMatchBreakdown(
    business: BusinessProfile,
    investor: InvestorProfile
  ): MatchBreakdown {
    // Demo calculation - in real app would use TF-IDF and ML
    const sectorSimilarity = this.calculateSectorSimilarity(business, investor);
    const stageMatch = this.calculateStageMatch(business, investor);
    const amountCompatibility = this.calculateAmountCompatibility(business, investor);

    return {
      sectorSimilarity,
      stageMatch,
      amountCompatibility,
    };
  }

  static calculateSectorSimilarity(
    business: BusinessProfile,
    investor: InvestorProfile
  ): number {
    // Demo: Check if business sector is in investor's preferred sectors
    if (investor.preferredSectors.includes(business.sector)) {
      return 90;
    }
    return 50;
  }

  static calculateStageMatch(
    business: BusinessProfile,
    investor: InvestorProfile
  ): number {
    // Demo: Check if business stage is in investor's preferred stages
    if (investor.preferredStages.includes(business.stage)) {
      return 85;
    }
    return 40;
  }

  static calculateAmountCompatibility(
    business: BusinessProfile,
    investor: InvestorProfile
  ): number {
    // Demo: Check if funding requirement is within investor's range
    if (
      business.fundingRequirement >= investor.minInvestment &&
      business.fundingRequirement <= investor.maxInvestment
    ) {
      return 80;
    }
    return 30;
  }

  static calculateCompositeScore(breakdown: MatchBreakdown): number {
    // Formula: (0.5 × Sector Similarity) + (0.3 × Stage Match) + (0.2 × Amount Compatibility)
    return Math.round(
      breakdown.sectorSimilarity * 0.5 +
        breakdown.stageMatch * 0.3 +
        breakdown.amountCompatibility * 0.2
    );
  }

  static saveRecommendation(businessId: string): void {
    mockStorage.addSavedRecommendation(businessId);
  }

  static unsaveRecommendation(businessId: string): void {
    mockStorage.removeSavedRecommendation(businessId);
  }

  static getSavedRecommendations(): string[] {
    return mockStorage.get().savedRecommendations;
  }
}
