import { BusinessProfile, FinancialYear } from "@/types/domain";
import { mockBusinesses } from "@/lib/mock-data";

export class BusinessService {
  static getBusinessById(id: string): BusinessProfile | undefined {
    return mockBusinesses.find((b) => b.id === id);
  }

  static getBusinessByUserId(userId: string): BusinessProfile | undefined {
    return mockBusinesses.find((b) => b.userId === userId);
  }

  static getAllBusinesses(): BusinessProfile[] {
    return mockBusinesses;
  }

  static updateBusinessProfile(
    id: string,
    updates: Partial<BusinessProfile>
  ): BusinessProfile | null {
    const business = this.getBusinessById(id);
    if (!business) return null;

    Object.assign(business, updates, { updatedAt: new Date() });
    return business;
  }

  static addFinancialYear(
    businessId: string,
    financialYear: Omit<FinancialYear, "id" | "businessId">
  ): FinancialYear {
    const business = this.getBusinessById(businessId);
    if (!business) throw new Error("Business not found");

    const newFinancialYear: FinancialYear = {
      ...financialYear,
      id: `fin-${Date.now()}`,
      businessId,
    };

    business.financials.push(newFinancialYear);
    business.updatedAt = new Date();
    return newFinancialYear;
  }

  static updateFinancialYear(
    businessId: string,
    financialYearId: string,
    updates: Partial<FinancialYear>
  ): FinancialYear | null {
    const business = this.getBusinessById(businessId);
    if (!business) return null;

    const financialYear = business.financials.find((f) => f.id === financialYearId);
    if (!financialYear) return null;

    Object.assign(financialYear, updates);
    business.updatedAt = new Date();
    return financialYear;
  }

  static deleteFinancialYear(businessId: string, financialYearId: string): boolean {
    const business = this.getBusinessById(businessId);
    if (!business) return false;

    const index = business.financials.findIndex((f) => f.id === financialYearId);
    if (index === -1) return false;

    business.financials.splice(index, 1);
    business.updatedAt = new Date();
    return true;
  }

  static calculateProfileCompleteness(business: BusinessProfile): number {
    let completed = 0;
    let total = 0;

    // Basic fields
    const basicFields = [
      "businessName",
      "description",
      "sector",
      "yearEstablished",
      "stage",
      "location",
      "fundingRequirement",
    ];
    total += basicFields.length;
    basicFields.forEach((field) => {
      if (business[field as keyof BusinessProfile]) completed++;
    });

    // Financials
    if (business.financials.length > 0) {
      completed++;
      total++;
    }

    // Documents
    if (business.documents.length >= 3) {
      completed++;
      total++;
    }

    return Math.round((completed / total) * 100);
  }
}
