import { Card, CardContent } from "@/components/ui/card";
import { CheckCircle, Upload, MessageSquare, TrendingUp } from "lucide-react";

export default function HowItWorksPage() {
  return (
    <div className="py-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h1 className="text-4xl font-bold text-primary-text mb-4">
            How Venture Bridge Works
          </h1>
          <p className="text-lg text-secondary-text max-w-2xl mx-auto">
            A simple, transparent process connecting businesses with investors
          </p>
        </div>

        {/* For Businesses */}
        <div className="mb-20">
          <h2 className="text-2xl font-bold text-primary-text mb-8">
            For Business Owners
          </h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: Upload,
                title: "Create Profile",
                desc: "Build a comprehensive business profile with financial data and funding requirements.",
              },
              {
                icon: CheckCircle,
                title: "Upload Documents",
                desc: "Submit business registration, tax certificates, and identity documents for verification.",
              },
              {
                icon: TrendingUp,
                title: "Get Trust Score",
                desc: "Receive a quantified Trust Score based on document verification and profile completeness.",
              },
              {
                icon: MessageSquare,
                title: "Connect with Investors",
                desc: "Get matched with compatible investors and communicate through secure messaging.",
              },
            ].map((step) => (
              <Card key={step.title}>
                <CardContent className="p-6">
                  <div className="w-10 h-10 rounded-lg bg-light-emerald flex items-center justify-center mb-4">
                    <step.icon className="w-5 h-5 text-primary-emerald" />
                  </div>
                  <h3 className="font-semibold text-primary-text mb-2">{step.title}</h3>
                  <p className="text-sm text-secondary-text">{step.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>

        {/* For Investors */}
        <div>
          <h2 className="text-2xl font-bold text-primary-text mb-8">
            For Investors
          </h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                icon: Upload,
                title: "Define Preferences",
                desc: "Set your investment criteria including sectors, stages, and ticket size ranges.",
              },
              {
                icon: TrendingUp,
                title: "Receive Recommendations",
                desc: "Get AI-powered business recommendations with match scores and compatibility analysis.",
              },
              {
                icon: CheckCircle,
                title: "Review Profiles",
                desc: "Access verified business profiles with Trust Scores, financial data, and analytics.",
              },
              {
                icon: MessageSquare,
                title: "Connect & Invest",
                desc: "Communicate with businesses, conduct due diligence, and make investment decisions.",
              },
            ].map((step) => (
              <Card key={step.title}>
                <CardContent className="p-6">
                  <div className="w-10 h-10 rounded-lg bg-light-emerald flex items-center justify-center mb-4">
                    <step.icon className="w-5 h-5 text-primary-emerald" />
                  </div>
                  <h3 className="font-semibold text-primary-text mb-2">{step.title}</h3>
                  <p className="text-sm text-secondary-text">{step.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>

        {/* Key Features */}
        <div className="mt-20">
          <h2 className="text-2xl font-bold text-primary-text mb-8">
            Key Platform Features
          </h2>
          <div className="grid md:grid-cols-2 gap-6">
            {[
              {
                title: "Document Verification",
                desc: "OCR-powered verification system that authenticates business documents and extracts key information for consistency checking.",
              },
              {
                title: "Trust Score",
                desc: "Composite score (0-100) based on document completeness, profile consistency, and financial data quality.",
              },
              {
                title: "Tier-Based Ranking",
                desc: "Three-tier classification system: Tier 1 (high-revenue, verified), Tier 2 (mid-stage), Tier 3 (early-stage).",
              },
              {
                title: "AI Recommendations",
                desc: "Intelligent matching using sector similarity, stage compatibility, and investment amount alignment.",
              },
              {
                title: "Predictive Analytics",
                desc: "Funding success probability, risk classification, ROI estimates, and business health scores.",
              },
              {
                title: "Secure Messaging",
                desc: "In-platform communication system for direct investor-business interaction.",
              },
            ].map((feature) => (
              <Card key={feature.title}>
                <CardContent className="p-6">
                  <h3 className="font-semibold text-primary-text mb-2">{feature.title}</h3>
                  <p className="text-sm text-secondary-text">{feature.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
