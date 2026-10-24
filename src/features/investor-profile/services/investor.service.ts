import { InvestorProfile } from "@/types/domain";
import { mockInvestors } from "@/lib/mock-data";

export class InvestorService {
  static getInvestorById(id: string): InvestorProfile | undefined {
    return mockInvestors.find((i) => i.id === id);
  }

  static getInvestorByUserId(userId: string): InvestorProfile | undefined {
    return mockInvestors.find((i) => i.userId === userId);
  }

  static getAllInvestors(): InvestorProfile[] {
    return mockInvestors;
  }

  static updateInvestorProfile(
    id: string,
    updates: Partial<InvestorProfile>
  ): InvestorProfile | null {
    const investor = this.getInvestorById(id);
    if (!investor) return null;

    Object.assign(investor, updates, { updatedAt: new Date() });
    return investor;
  }

  static calculateProfileCompleteness(investor: InvestorProfile): number {
    let completed = 0;
    let total = 0;

    // Basic fields
    const basicFields = [
      "name",
      "type",
      "biography",
      "preferredSectors",
      "preferredStages",
      "minInvestment",
      "maxInvestment",
      "preferredGeography",
    ];
    total += basicFields.length;
    basicFields.forEach((field) => {
      const value = investor[field as keyof InvestorProfile];
      if (Array.isArray(value) ? value.length > 0 : value) completed++;
    });

    return Math.round((completed / total) * 100);
  }
}
