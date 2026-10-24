"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { Card, CardContent } from "@/components/ui/card";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { AnalyticsService } from "@/features/predictive-analytics/services/analytics.service";
import { formatCurrency } from "@/lib/utils";
import { ScoreIndicator } from "@/components/shared/score-indicator";
import { StatusBadge } from "@/components/shared/status-badge";
import { BarChart3, TrendingUp, AlertCircle, CheckCircle, Shield } from "lucide-react";

export default function DashboardPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    // Give the auth provider time to initialize
    const timer = setTimeout(() => {
      setIsChecking(false);
      if (!isAuthenticated) {
        router.push("/login");
      }
    }, 500);

    return () => clearTimeout(timer);
  }, [isAuthenticated, router]);

  if (isChecking) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-emerald mx-auto mb-4"></div>
          <p className="text-secondary-text">Loading...</p>
        </div>
      </div>
    );
  }

  if (!user) return null;

  if (user.role === "business") {
    return <BusinessDashboard userId={user.id} />;
  }

  if (user.role === "investor") {
    return <InvestorDashboard userId={user.id} />;
  }

  if (user.role === "admin") {
    return <AdminDashboard />;
  }

  return null;
}

function BusinessDashboard({ userId }: { userId: string }) {
  const business = BusinessService.getBusinessByUserId(userId);
  const prediction = business ? AnalyticsService.getPredictionForBusiness(business.id) : null;

  if (!business) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          No business profile found
        </h2>
        <p className="text-secondary-text mb-4">
          Create your business profile to get started
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Welcome back, {business.businessName}
        </h1>
        <p className="text-secondary-text">
          Here's an overview of your business performance
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm text-secondary-text">Trust Score</p>
              <Shield className="w-4 h-4 text-primary-emerald" />
            </div>
            <ScoreIndicator score={business.trustScore} size="md" showLabel={false} />
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm text-secondary-text">Profile Completeness</p>
              <CheckCircle className="w-4 h-4 text-primary-emerald" />
            </div>
            <p className="text-2xl font-bold text-primary-text">
              {business.profileCompleteness}%
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm text-secondary-text">Business Health</p>
              <BarChart3 className="w-4 h-4 text-primary-emerald" />
            </div>
            <p className="text-2xl font-bold text-primary-text">
              {prediction?.businessHealthScore || "N/A"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm text-secondary-text">Funding Success</p>
              <TrendingUp className="w-4 h-4 text-primary-emerald" />
            </div>
            <p className="text-2xl font-bold text-primary-text">
              {prediction?.fundingSuccessProbability ? `${prediction.fundingSuccessProbability}%` : "N/A"}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Status Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardContent className="p-6">
            <h3 className="font-semibold text-primary-text mb-4">Verification Status</h3>
            <div className="flex items-center justify-between">
              <StatusBadge status={business.verificationStatus} type="verification" />
              <p className="text-sm text-secondary-text">
                {business.verificationStatus === "verified"
                  ? "All documents verified"
                  : "Pending review"}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <h3 className="font-semibold text-primary-text mb-4">Risk Assessment</h3>
            <div className="flex items-center justify-between">
              {prediction && (
                <StatusBadge status={prediction.riskCategory} type="risk" />
              )}
              <p className="text-sm text-secondary-text">
                {prediction?.riskCategory === "low"
                  ? "Low risk investment"
                  : prediction?.riskCategory === "moderate"
                  ? "Moderate risk profile"
                  : "High risk - attention needed"}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Financials */}
      <Card>
        <CardContent className="p-6">
          <h3 className="font-semibold text-primary-text mb-4">Latest Financial Data</h3>
          {business.financials.length > 0 ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-sm text-secondary-text">Revenue</p>
                <p className="text-lg font-semibold text-primary-text">
                  {formatCurrency(business.financials[business.financials.length - 1].revenue)}
                </p>
              </div>
              <div>
                <p className="text-sm text-secondary-text">Profit</p>
                <p className="text-lg font-semibold text-primary-text">
                  {formatCurrency(business.financials[business.financials.length - 1].profit)}
                </p>
              </div>
              <div>
                <p className="text-sm text-secondary-text">Growth Rate</p>
                <p className="text-lg font-semibold text-primary-text">
                  {business.financials[business.financials.length - 1].growthRate}%
                </p>
              </div>
              <div>
                <p className="text-sm text-secondary-text">Valuation</p>
                <p className="text-lg font-semibold text-primary-text">
                  {formatCurrency(business.financials[business.financials.length - 1].valuation)}
                </p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-secondary-text">No financial data available</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function InvestorDashboard({ userId }: { userId: string }) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Welcome back, Investor
        </h1>
        <p className="text-secondary-text">
          Discover new investment opportunities tailored to your preferences
        </p>
      </div>

      <Card>
        <CardContent className="p-12 text-center">
          <BarChart3 className="w-12 h-12 text-primary-emerald mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-primary-text mb-2">
            Investment Dashboard
          </h3>
          <p className="text-secondary-text mb-6">
            Explore recommendations and discover businesses from the sidebar
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function AdminDashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Admin Dashboard
        </h1>
        <p className="text-secondary-text">
          Platform overview and governance
        </p>
      </div>

      <Card>
        <CardContent className="p-12 text-center">
          <AlertCircle className="w-12 h-12 text-primary-emerald mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-primary-text mb-2">
            Administration Panel
          </h3>
          <p className="text-secondary-text mb-6">
            Manage users, verifications, and platform analytics from the sidebar
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
