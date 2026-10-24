"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/shared/status-badge";
import { formatCurrency } from "@/lib/utils";
import { Search, Filter } from "lucide-react";
import { BusinessStage, BusinessTier } from "@/types/domain";

export default function DiscoverPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [businesses, setBusinesses] = useState<any[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSector, setSelectedSector] = useState("");
  const [selectedStage, setSelectedStage] = useState("");
  const [selectedTier, setSelectedTier] = useState("");

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "investor") {
      setBusinesses(BusinessService.getAllBusinesses());
    }
  }, [isAuthenticated, user, router]);

  const filteredBusinesses = businesses.filter((business) => {
    const matchesSearch =
      searchQuery === "" ||
      business.businessName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      business.sector.toLowerCase().includes(searchQuery.toLowerCase()) ||
      business.description.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesSector = selectedSector === "" || business.sector === selectedSector;
    const matchesStage = selectedStage === "" || business.stage === selectedStage;
    const matchesTier = selectedTier === "" || business.tier === selectedTier;

    return matchesSearch && matchesSector && matchesStage && matchesTier;
  });

  const sectorOptions = [
    { value: "", label: "All Sectors" },
    { value: "Agriculture Technology", label: "Agriculture Technology" },
    { value: "Health Technology", label: "Health Technology" },
    { value: "Fintech", label: "Fintech" },
    { value: "Logistics", label: "Logistics" },
    { value: "Climate Technology", label: "Climate Technology" },
  ];

  const stageOptions = [
    { value: "", label: "All Stages" },
    { value: "idea", label: "Idea" },
    { value: "mvp", label: "MVP" },
    { value: "early", label: "Early Stage" },
    { value: "growth", label: "Growth" },
    { value: "established", label: "Established" },
  ];

  const tierOptions = [
    { value: "", label: "All Tiers" },
    { value: "tier_1", label: "Tier 1" },
    { value: "tier_2", label: "Tier 2" },
    { value: "tier_3", label: "Tier 3" },
  ];

  const clearFilters = () => {
    setSearchQuery("");
    setSelectedSector("");
    setSelectedStage("");
    setSelectedTier("");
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
          Discover Businesses
        </h1>
        <p className="text-secondary-text">
          Search and filter verified investment opportunities
        </p>
      </div>

      {/* Search and Filters */}
      <Card>
        <CardContent className="p-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="md:col-span-2">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-text" />
                <input
                  type="text"
                  placeholder="Search businesses..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full h-10 pl-10 pr-4 rounded-lg border border-border bg-surface text-sm focus:outline-none focus:ring-2 focus:ring-primary-emerald"
                />
              </div>
            </div>
            <Select
              options={sectorOptions}
              value={selectedSector}
              onChange={setSelectedSector}
            />
            <Select
              options={stageOptions}
              value={selectedStage}
              onChange={setSelectedStage}
            />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
            <Select
              options={tierOptions}
              value={selectedTier}
              onChange={setSelectedTier}
            />
            <div className="md:col-span-2 flex items-center justify-end gap-2">
              <Button variant="ghost" onClick={clearFilters}>
                Clear Filters
              </Button>
              <span className="text-sm text-secondary-text">
                {filteredBusinesses.length} results
              </span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Results */}
      <div className="grid gap-4">
        {filteredBusinesses.map((business) => (
          <Card key={business.id}>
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
                      {business.sector} • {business.location}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={business.verificationStatus} type="verification" />
                  <StatusBadge status={business.tier} type="tier" />
                </div>
              </div>

              <p className="text-sm text-secondary-text mb-4 line-clamp-2">
                {business.description}
              </p>

              <div className="grid grid-cols-4 gap-4 mb-4 text-sm">
                <div>
                  <p className="text-secondary-text">Stage</p>
                  <p className="font-medium text-primary-text capitalize">
                    {business.stage}
                  </p>
                </div>
                <div>
                  <p className="text-secondary-text">Trust Score</p>
                  <p className="font-medium text-primary-text">
                    {business.trustScore}
                  </p>
                </div>
                <div>
                  <p className="text-secondary-text">Founded</p>
                  <p className="font-medium text-primary-text">
                    {business.yearEstablished}
                  </p>
                </div>
                <div>
                  <p className="text-secondary-text">Funding</p>
                  <p className="font-medium text-primary-text">
                    {formatCurrency(business.fundingRequirement)}
                  </p>
                </div>
              </div>

              <Button size="sm">View Full Profile</Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
