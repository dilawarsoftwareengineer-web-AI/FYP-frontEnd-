import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { mockBusinesses } from "@/lib/mock-data";
import { StatusBadge } from "@/components/shared/status-badge";
import { formatCurrency } from "@/lib/utils";
import Link from "next/link";

export default function ExplorePage() {
  return (
    <div className="py-20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-primary-text mb-4">
            Explore Businesses
          </h1>
          <p className="text-lg text-secondary-text max-w-2xl mx-auto">
            Discover verified investment opportunities across Pakistan
          </p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {mockBusinesses.map((business) => (
            <Card key={business.id} className="hover:shadow-lg transition-shadow">
              <CardContent className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-lg bg-light-emerald flex items-center justify-center text-primary-emerald font-semibold">
                      {business.businessName.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <h3 className="font-semibold text-primary-text">
                        {business.businessName}
                      </h3>
                      <p className="text-sm text-secondary-text">{business.sector}</p>
                    </div>
                  </div>
                  <StatusBadge status={business.tier} type="tier" />
                </div>

                <p className="text-sm text-secondary-text mb-4 line-clamp-2">
                  {business.description}
                </p>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-secondary-text">Location</span>
                    <span className="text-primary-text">{business.location}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-secondary-text">Stage</span>
                    <span className="text-primary-text capitalize">{business.stage}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-secondary-text">Funding Required</span>
                    <span className="text-primary-text font-medium">
                      {formatCurrency(business.fundingRequirement)}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-secondary-text">Trust Score</span>
                    <span className="text-primary-text font-medium">{business.trustScore}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2 mb-4">
                  <StatusBadge status={business.verificationStatus} type="verification" />
                  <Badge variant="emerald">{business.profileCompleteness}% Complete</Badge>
                </div>

                <Link href={`/businesses/${business.id}`}>
                  <Button variant="secondary" className="w-full">
                    View Profile
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="mt-12 text-center">
          <Link href="/register">
            <Button variant="primary">Create Account to Connect</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
