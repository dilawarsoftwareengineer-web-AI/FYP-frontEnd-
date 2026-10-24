"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { RecommendationsService } from "@/features/recommendations/services/recommendations.service";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/shared/status-badge";
import { formatCurrency } from "@/lib/utils";
import { Bookmark, BookmarkCheck } from "lucide-react";
import { toast } from "sonner";
import Link from "next/link";

export default function RecommendationsPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [recommendations, setRecommendations] = useState<any[]>([]);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "investor") {
      const recs = RecommendationsService.getRecommendationsForInvestor(user.id);
      setRecommendations(recs);
    }
  }, [isAuthenticated, user, router]);

  const handleSave = (businessId: string, saved: boolean) => {
    if (saved) {
      RecommendationsService.unsaveRecommendation(businessId);
      toast.success("Removed from saved");
    } else {
      RecommendationsService.saveRecommendation(businessId);
      toast.success("Saved to opportunities");
    }

    setRecommendations(
      recommendations.map((r) =>
        r.businessId === businessId ? { ...r, saved: !saved } : r
      )
    );
  };

  if (!user || user.role !== "investor") {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          Investor access required
        </h2>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Recommendations
        </h1>
        <p className="text-secondary-text">
          AI-powered business recommendations based on your preferences
        </p>
      </div>

      <div className="grid gap-4">
        {recommendations
          .sort((a, b) => b.matchScore - a.matchScore)
          .map((rec) => {
            const business = BusinessService.getBusinessById(rec.businessId);
            if (!business) return null;

            return (
              <Card key={rec.id}>
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-lg bg-light-emerald flex items-center justify-center text-primary-emerald font-semibold">
                        {business.businessName.slice(0, 2).toUpperCase()}
                      </div>
                      <div>
                        <h3 className="font-semibold text-primary-text">
                          {business.businessName}
                        </h3>
                        <p className="text-sm text-secondary-text">
                          {business.sector}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-2xl font-bold text-primary-emerald">
                        {rec.matchScore}%
                      </p>
                      <p className="text-xs text-secondary-text">Match Score</p>
                    </div>
                  </div>

                  <p className="text-sm text-secondary-text mb-4 line-clamp-2">
                    {business.description}
                  </p>

                  <div className="grid grid-cols-4 gap-4 mb-4 text-sm">
                    <div>
                      <p className="text-secondary-text">Sector Match</p>
                      <p className="font-medium text-primary-text">
                        {rec.matchBreakdown.sectorSimilarity}%
                      </p>
                    </div>
                    <div>
                      <p className="text-secondary-text">Stage Match</p>
                      <p className="font-medium text-primary-text">
                        {rec.matchBreakdown.stageMatch}%
                      </p>
                    </div>
                    <div>
                      <p className="text-secondary-text">Amount Match</p>
                      <p className="font-medium text-primary-text">
                        {rec.matchBreakdown.amountCompatibility}%
                      </p>
                    </div>
                    <div>
                      <p className="text-secondary-text">Funding</p>
                      <p className="font-medium text-primary-text">
                        {formatCurrency(business.fundingRequirement)}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <StatusBadge status={business.verificationStatus} type="verification" />
                      <StatusBadge status={business.tier} type="tier" />
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleSave(rec.businessId, rec.saved)}
                      >
                        {rec.saved ? (
                          <BookmarkCheck className="w-4 h-4 text-primary-emerald" />
                        ) : (
                          <Bookmark className="w-4 h-4" />
                        )}
                      </Button>
                      <Link href={`/dashboard/discover`}>
                        <Button size="sm">View Profile</Button>
                      </Link>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
      </div>
    </div>
  );
}
