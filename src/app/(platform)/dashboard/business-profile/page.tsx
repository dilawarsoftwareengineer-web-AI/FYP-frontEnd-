"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/shared/status-badge";
import { ScoreIndicator } from "@/components/shared/score-indicator";
import { formatCurrency } from "@/lib/utils";
import { BusinessStage } from "@/types/domain";
import { toast } from "sonner";

export default function BusinessProfilePage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [business, setBusiness] = useState<any>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    businessName: "",
    description: "",
    sector: "",
    yearEstablished: "",
    stage: "",
    location: "",
    fundingRequirement: "",
  });

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "business") {
      const businessData = BusinessService.getBusinessByUserId(user.id);
      if (businessData) {
        setBusiness(businessData);
        setFormData({
          businessName: businessData.businessName,
          description: businessData.description,
          sector: businessData.sector,
          yearEstablished: businessData.yearEstablished.toString(),
          stage: businessData.stage,
          location: businessData.location,
          fundingRequirement: businessData.fundingRequirement.toString(),
        });
      }
    }
  }, [isAuthenticated, user, router]);

  const handleSave = () => {
    if (!business) return;

    BusinessService.updateBusinessProfile(business.id, {
      businessName: formData.businessName,
      description: formData.description,
      sector: formData.sector,
      yearEstablished: parseInt(formData.yearEstablished),
      stage: formData.stage as BusinessStage,
      location: formData.location,
      fundingRequirement: parseInt(formData.fundingRequirement),
    });

    setBusiness({
      ...business,
      ...formData,
      yearEstablished: parseInt(formData.yearEstablished),
      fundingRequirement: parseInt(formData.fundingRequirement),
    });

    setIsEditing(false);
    toast.success("Profile updated successfully");
  };

  if (!business) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          No business profile found
        </h2>
      </div>
    );
  }

  const sectorOptions = [
    { value: "Agriculture Technology", label: "Agriculture Technology" },
    { value: "Health Technology", label: "Health Technology" },
    { value: "Fintech", label: "Fintech" },
    { value: "Logistics", label: "Logistics" },
    { value: "Climate Technology", label: "Climate Technology" },
    { value: "E-commerce", label: "E-commerce" },
    { value: "Software", label: "Software" },
  ];

  const stageOptions = [
    { value: "idea", label: "Idea Stage" },
    { value: "mvp", label: "MVP" },
    { value: "early", label: "Early Stage" },
    { value: "growth", label: "Growth Stage" },
    { value: "established", label: "Established" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Business Profile
          </h1>
          <p className="text-secondary-text">
            Manage your business information and financial data
          </p>
        </div>
        {!isEditing && (
          <Button onClick={() => setIsEditing(true)}>Edit Profile</Button>
        )}
      </div>

      {/* Overview Card */}
      <Card>
        <CardHeader>
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-lg bg-light-emerald flex items-center justify-center text-primary-emerald font-bold text-xl">
                {business.businessName.slice(0, 2).toUpperCase()}
              </div>
              <div>
                <h2 className="text-xl font-semibold text-primary-text">
                  {business.businessName}
                </h2>
                <p className="text-sm text-secondary-text">{business.sector}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <StatusBadge status={business.verificationStatus} type="verification" />
              <StatusBadge status={business.tier} type="tier" />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div>
              <p className="text-sm text-secondary-text">Trust Score</p>
              <ScoreIndicator score={business.trustScore} size="sm" showLabel={false} />
            </div>
            <div>
              <p className="text-sm text-secondary-text">Profile Complete</p>
              <p className="text-lg font-semibold text-primary-text">
                {business.profileCompleteness}%
              </p>
            </div>
            <div>
              <p className="text-sm text-secondary-text">Founded</p>
              <p className="text-lg font-semibold text-primary-text">
                {business.yearEstablished}
              </p>
            </div>
            <div>
              <p className="text-sm text-secondary-text">Location</p>
              <p className="text-lg font-semibold text-primary-text">
                {business.location}
              </p>
            </div>
          </div>

          {isEditing ? (
            <div className="space-y-4">
              <Input
                label="Business Name"
                value={formData.businessName}
                onChange={(e) =>
                  setFormData({ ...formData, businessName: e.target.value })
                }
              />
              <Textarea
                label="Description"
                value={formData.description}
                onChange={(e) =>
                  setFormData({ ...formData, description: e.target.value })
                }
                rows={3}
              />
              <Select
                label="Sector"
                options={sectorOptions}
                value={formData.sector}
                onChange={(value) => setFormData({ ...formData, sector: value })}
              />
              <Input
                label="Year Established"
                type="number"
                value={formData.yearEstablished}
                onChange={(e) =>
                  setFormData({ ...formData, yearEstablished: e.target.value })
                }
              />
              <Select
                label="Business Stage"
                options={stageOptions}
                value={formData.stage}
                onChange={(value) => setFormData({ ...formData, stage: value })}
              />
              <Input
                label="Location"
                value={formData.location}
                onChange={(e) =>
                  setFormData({ ...formData, location: e.target.value })
                }
              />
              <Input
                label="Funding Requirement (PKR)"
                type="number"
                value={formData.fundingRequirement}
                onChange={(e) =>
                  setFormData({ ...formData, fundingRequirement: e.target.value })
                }
              />
              <div className="flex gap-3">
                <Button onClick={handleSave}>Save Changes</Button>
                <Button
                  variant="secondary"
                  onClick={() => setIsEditing(false)}
                >
                  Cancel
                </Button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <p className="text-sm text-secondary-text mb-1">Description</p>
                <p className="text-primary-text">{business.description}</p>
              </div>
              <div>
                <p className="text-sm text-secondary-text mb-1">
                  Funding Required
                </p>
                <p className="text-lg font-semibold text-primary-text">
                  {formatCurrency(business.fundingRequirement)}
                </p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Financial Data */}
      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Financial Data</h3>
        </CardHeader>
        <CardContent>
          {business.financials.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Year
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Revenue
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Profit
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Growth Rate
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Valuation
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {business.financials.map((financial: any) => (
                    <tr key={financial.id} className="border-b border-border">
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {financial.year}
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {formatCurrency(financial.revenue)}
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {formatCurrency(financial.profit)}
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {financial.growthRate}%
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {formatCurrency(financial.valuation)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-secondary-text">
              No financial data available
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
