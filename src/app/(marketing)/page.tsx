import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { CheckCircle, BarChart3, Shield, TrendingUp, MessageSquare, Zap } from "lucide-react";

export default function HomePage() {
  return (
    <div className="flex flex-col">
      {/* Hero Section */}
      <section className="bg-gradient-to-b from-primary-background to-surface py-20 lg:py-32">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <h1 className="text-4xl lg:text-5xl font-bold text-primary-text leading-tight mb-6">
                Where ambitious businesses meet the right investors
              </h1>
              <p className="text-lg text-secondary-text mb-8 max-w-xl">
                Venture Bridge helps startups discover aligned investors through
                verified profiles, structured information, and investment
                intelligence.
              </p>
              <div className="flex flex-col sm:flex-row gap-4">
                <Link href="/register">
                  <Button variant="primary" size="lg" className="w-full sm:w-auto">
                    Get Started
                  </Button>
                </Link>
                <Link href="/explore">
                  <Button variant="secondary" size="lg" className="w-full sm:w-auto">
                    Explore Businesses
                  </Button>
                </Link>
              </div>
            </div>

            <div className="relative">
              <Card className="shadow-2xl">
                <CardContent className="p-6">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-primary-emerald flex items-center justify-center text-white font-semibold">
                          AT
                        </div>
                        <div>
                          <p className="font-semibold text-primary-text">AgriTech Solutions</p>
                          <p className="text-sm text-secondary-text">Agriculture Technology</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="text-lg font-bold text-primary-emerald">85%</p>
                        <p className="text-xs text-secondary-text">Match Score</p>
                      </div>
                    </div>
                    <div className="h-px bg-border" />
                    <div className="grid grid-cols-3 gap-4 text-center">
                      <div>
                        <p className="text-sm text-secondary-text">Trust Score</p>
                        <p className="text-lg font-semibold text-primary-text">85</p>
                      </div>
                      <div>
                        <p className="text-sm text-secondary-text">Tier</p>
                        <p className="text-lg font-semibold text-primary-emerald">1</p>
                      </div>
                      <div>
                        <p className="text-sm text-secondary-text">Funding</p>
                        <p className="text-lg font-semibold text-primary-text">5M</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* Trust & Capabilities */}
      <section className="py-20 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-4 gap-8">
            {[
              { icon: Shield, title: "Verified Profiles", desc: "Document verification and Trust Score" },
              { icon: Zap, title: "Smart Matching", desc: "AI-powered investor recommendations" },
              { icon: BarChart3, title: "Financial Analytics", desc: "Comprehensive business insights" },
              { icon: TrendingUp, title: "Funding Readiness", desc: "Predictive analytics and reports" },
            ].map((feature) => (
              <div key={feature.title} className="text-center">
                <div className="w-12 h-12 rounded-lg bg-light-emerald flex items-center justify-center mx-auto mb-4">
                  <feature.icon className="w-6 h-6 text-primary-emerald" />
                </div>
                <h3 className="font-semibold text-primary-text mb-2">{feature.title}</h3>
                <p className="text-sm text-secondary-text">{feature.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 bg-primary-background">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-primary-text mb-4">
              Platform Features
            </h2>
            <p className="text-lg text-secondary-text max-w-2xl mx-auto">
              Everything you need to connect with the right investment opportunities
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {[
              {
                title: "Intelligent Investor Matching",
                desc: "AI-powered recommendations based on sector preferences, business stage, and investment amount compatibility.",
              },
              {
                title: "Document Verification",
                desc: "OCR-powered verification of business documents with composite Trust Score calculation.",
              },
              {
                title: "Trust Score System",
                desc: "Quantified credibility metric based on document completeness, profile consistency, and financial data.",
              },
              {
                title: "Tier-Based Rankings",
                desc: "Three-tier classification system (Tier 1, 2, 3) for quick investor assessment.",
              },
              {
                title: "Predictive Analytics",
                desc: "Funding success probability, risk classification, and ROI estimates for informed decisions.",
              },
              {
                title: "Financial Health Dashboards",
                desc: "Interactive charts for revenue growth, profit trends, burn rate, and runway analysis.",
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
      </section>

      {/* How It Works */}
      <section className="py-20 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-primary-text mb-4">
              How It Works
            </h2>
            <p className="text-lg text-secondary-text max-w-2xl mx-auto">
              Simple steps to get started
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {[
              {
                step: "1",
                title: "Create Your Profile",
                desc: "Sign up and build your business or investor profile with detailed information.",
              },
              {
                step: "2",
                title: "Get Verified",
                desc: "Upload documents for verification and receive your Trust Score.",
              },
              {
                step: "3",
                title: "Connect & Grow",
                desc: "Discover matches, communicate securely, and close deals.",
              },
            ].map((item) => (
              <div key={item.step} className="relative">
                <div className="w-12 h-12 rounded-full bg-primary-emerald text-white flex items-center justify-center font-bold text-lg mb-4">
                  {item.step}
                </div>
                <h3 className="font-semibold text-primary-text mb-2">{item.title}</h3>
                <p className="text-sm text-secondary-text">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-primary-navy text-white">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl font-bold mb-4">
            Ready to connect with the right opportunities?
          </h2>
          <p className="text-lg text-gray-300 mb-8">
            Join Venture Bridge today and start your investment journey.
          </p>
          <Link href="/register">
            <Button variant="primary" size="lg" className="w-full sm:w-auto">
              Create Free Account
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}
