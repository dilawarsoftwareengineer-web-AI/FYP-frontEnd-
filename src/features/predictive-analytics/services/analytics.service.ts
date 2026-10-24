import { Prediction, FundabilityReport, SectorBenchmark } from "@/types/domain";
import { mockPredictions, mockBusinesses } from "@/lib/mock-data";

export class AnalyticsService {
  static getPredictionForBusiness(businessId: string): Prediction | undefined {
    return mockPredictions.find((p) => p.businessId === businessId);
  }

  static calculateBusinessHealthScore(business: any): number {
    // Demo calculation based on financial metrics
    const { financials } = business;
    if (!financials || financials.length === 0) return 50;

    const latest = financials[financials.length - 1];
    let score = 50;

    // Growth rate contribution
    if (latest.growthRate > 30) score += 20;
    else if (latest.growthRate > 20) score += 15;
    else if (latest.growthRate > 10) score += 10;

    // Profit margin contribution
    if (latest.profitMargin > 20) score += 15;
    else if (latest.profitMargin > 15) score += 10;
    else if (latest.profitMargin > 10) score += 5;

    // Revenue contribution
    if (latest.revenue > 20000000) score += 15;
    else if (latest.revenue > 10000000) score += 10;
    else if (latest.revenue > 5000000) score += 5;

    return Math.min(score, 100);
  }

  static calculateBurnRate(business: any): number {
    // Demo: Simplified burn rate calculation
    const { financials } = business;
    if (!financials || financials.length < 2) return 0;

    const latest = financials[financials.length - 1];
    const previous = financials[financials.length - 2];

    // Simple approximation: expenses = revenue - profit
    const expenses = latest.revenue - latest.profit;
    const previousExpenses = previous.revenue - previous.profit;

    return Math.round((expenses + previousExpenses) / 2 / 12); // Monthly average
  }

  static calculateRunway(business: any): number {
    // Demo: Runway based on funding received and burn rate
    const { financials } = business;
    if (!financials || financials.length === 0) return 0;

    const latest = financials[financials.length - 1];
    const burnRate = this.calculateBurnRate(business);

    if (burnRate === 0) return 0;

    const cash = latest.fundingReceived || 0;
    return Math.round(cash / burnRate);
  }

  static generateFundabilityReport(businessId: string): FundabilityReport {
    const business = mockBusinesses.find((b) => b.id === businessId);
    if (!business) throw new Error("Business not found");

    const prediction = this.getPredictionForBusiness(businessId);
    const sectorBenchmark = this.getSectorBenchmark(business.sector);

    const recommendations = this.generateRecommendations(business, prediction, sectorBenchmark);

    return {
      businessId,
      generatedAt: new Date(),
      summaryScore: prediction?.businessHealthScore || 70,
      financialMetrics: business.financials,
      riskHighlights: prediction?.riskCategory === "high"
        ? ["High burn rate", "Limited runway", "Early stage"]
        : prediction?.riskCategory === "moderate"
        ? ["Moderate growth", "Improving financials"]
        : ["Strong financial position", "Sustainable growth"],
      documentCompleteness: business.profileCompleteness,
      sectorBenchmark,
      recommendations,
    };
  }

  static getSectorBenchmark(sector: string): SectorBenchmark {
    // Demo sector benchmarks
    const benchmarks: Record<string, SectorBenchmark> = {
      "Agriculture Technology": {
        avgRevenue: 15000000,
        avgGrowthRate: 35,
        avgProfitMargin: 15,
        successRate: 65,
      },
      "Health Technology": {
        avgRevenue: 12000000,
        avgGrowthRate: 40,
        avgProfitMargin: 18,
        successRate: 70,
      },
      "Fintech": {
        avgRevenue: 20000000,
        avgGrowthRate: 45,
        avgProfitMargin: 20,
        successRate: 75,
      },
      "Logistics": {
        avgRevenue: 25000000,
        avgGrowthRate: 30,
        avgProfitMargin: 12,
        successRate: 60,
      },
      "Climate Technology": {
        avgRevenue: 10000000,
        avgGrowthRate: 50,
        avgProfitMargin: 14,
        successRate: 68,
      },
    };

    return benchmarks[sector] || {
      avgRevenue: 15000000,
      avgGrowthRate: 35,
      avgProfitMargin: 15,
      successRate: 65,
    };
  }

  static generateRecommendations(
    business: any,
    prediction: Prediction | undefined,
    benchmark: SectorBenchmark
  ): string[] {
    const recommendations: string[] = [];

    if (business.profileCompleteness < 90) {
      recommendations.push("Complete your profile to improve fundability score");
    }

    if (business.verificationStatus !== "verified") {
      recommendations.push("Complete document verification to build trust with investors");
    }

    if (prediction?.businessHealthScore && prediction.businessHealthScore < 70) {
      recommendations.push("Focus on improving profit margins and reducing operational costs");
    }

    if (prediction?.runway && prediction.runway < 6) {
      recommendations.push("Extend runway by reducing burn rate or securing bridge funding");
    }

    const latest = business.financials[business.financials.length - 1];
    if (latest && latest.growthRate < benchmark.avgGrowthRate) {
      recommendations.push("Accelerate growth to match sector benchmarks");
    }

    if (recommendations.length === 0) {
      recommendations.push("Your business shows strong fundability. Continue current trajectory.");
    }

    return recommendations;
  }
}
