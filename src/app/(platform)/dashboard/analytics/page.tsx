"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { AnalyticsService } from "@/features/predictive-analytics/services/analytics.service";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/shared/status-badge";
import { ScoreIndicator } from "@/components/shared/score-indicator";
import { formatCurrency } from "@/lib/utils";
import { BarChart3, TrendingUp, AlertTriangle, Activity } from "lucide-react";

export default function AnalyticsPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [business, setBusiness] = useState<any>(null);
  const [prediction, setPrediction] = useState<any>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "business") {
      const businessData = BusinessService.getBusinessByUserId(user.id);
      if (businessData) {
        setBusiness(businessData);
        const pred = AnalyticsService.getPredictionForBusiness(businessData.id);
        setPrediction(pred);
      }
    }
  }, [isAuthenticated, user, router]);

  if (!business) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          No business profile found
        </h2>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Predictive Analytics
        </h1>
        <p className="text-secondary-text">
          AI-powered insights for your business performance
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3 mb-2">
              <Activity className="w-5 h-5 text-primary-emerald" />
              <p className="text-sm text-secondary-text">Business Health</p>
            </div>
            <ScoreIndicator
              score={prediction?.businessHealthScore || 70}
              size="md"
              showLabel={false}
            />
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3 mb-2">
              <TrendingUp className="w-5 h-5 text-primary-emerald" />
              <p className="text-sm text-secondary-text">Funding Success</p>
            </div>
            <p className="text-2xl font-bold text-primary-text">
              {prediction?.fundingSuccessProbability
                ? `${prediction.fundingSuccessProbability}%`
                : "N/A"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3 mb-2">
              <BarChart3 className="w-5 h-5 text-primary-emerald" />
              <p className="text-sm text-secondary-text">Expected ROI</p>
            </div>
            <p className="text-2xl font-bold text-primary-text">
              {prediction?.expectedROI ? `${prediction.expectedROI}x` : "N/A"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-3 mb-2">
              <AlertTriangle className="w-5 h-5 text-primary-emerald" />
              <p className="text-sm text-secondary-text">Risk Level</p>
            </div>
            {prediction && (
              <StatusBadge status={prediction.riskCategory} type="risk" />
            )}
          </CardContent>
        </Card>
      </div>

      {/* Financial Metrics */}
      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Financial Health</h3>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <p className="text-sm text-secondary-text mb-2">Burn Rate</p>
              <p className="text-2xl font-bold text-primary-text">
                {formatCurrency(prediction?.burnRate || 0)}
                <span className="text-sm font-normal text-secondary-text">/month</span>
              </p>
            </div>
            <div>
              <p className="text-sm text-secondary-text mb-2">Runway</p>
              <p className="text-2xl font-bold text-primary-text">
                {prediction?.runway || 0}
                <span className="text-sm font-normal text-secondary-text"> months</span>
              </p>
            </div>
            <div>
              <p className="text-sm text-secondary-text mb-2">Funding Readiness</p>
              <p className="text-2xl font-bold text-primary-text">
                {prediction?.fundingReadiness || 0}%
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Risk Assessment */}
      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Risk Assessment</h3>
        </CardHeader>
        <CardContent>
          {prediction?.riskCategory === "high" ? (
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-error">
                <AlertTriangle className="w-4 h-4" />
                <p className="text-sm font-medium">High Risk Factors</p>
              </div>
              <ul className="text-sm text-secondary-text space-y-1 ml-6">
                <li>• Limited runway ({prediction.runway} months)</li>
                <li>• High burn rate relative to revenue</li>
                <li>• Early stage with limited financial history</li>
              </ul>
            </div>
          ) : prediction?.riskCategory === "moderate" ? (
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-warning">
                <AlertTriangle className="w-4 h-4" />
                <p className="text-sm font-medium">Moderate Risk Factors</p>
              </div>
              <ul className="text-sm text-secondary-text space-y-1 ml-6">
                <li>• Manageable runway ({prediction.runway} months)</li>
                <li>• Growth potential with proper funding</li>
                <li>• Improving financial metrics</li>
              </ul>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-success">
                <Activity className="w-4 h-4" />
                <p className="text-sm font-medium">Low Risk Profile</p>
              </div>
              <ul className="text-sm text-secondary-text space-y-1 ml-6">
                <li>• Strong financial position</li>
                <li>• Sustainable growth trajectory</li>
                <li>• Adequate runway for operations</li>
              </ul>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="text-sm text-secondary-text text-center py-4">
        * Analytics are generated using advanced predictive models.
      </div>
    </div>
  );
}
