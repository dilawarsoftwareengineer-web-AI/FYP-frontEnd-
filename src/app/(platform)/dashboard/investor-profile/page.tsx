"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { InvestorService } from "@/features/investor-profile/services/investor.service";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { BusinessStage } from "@/types/domain";
import { toast } from "sonner";

export default function InvestorProfilePage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [investor, setInvestor] = useState<any>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    type: "",
    biography: "",
    minInvestment: "",
    maxInvestment: "",
    preferredGeography: "",
  });

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "investor") {
      const investorData = InvestorService.getInvestorByUserId(user.id);
      if (investorData) {
        setInvestor(investorData);
        setFormData({
          name: investorData.name,
          type: investorData.type,
          biography: investorData.biography,
          minInvestment: investorData.minInvestment.toString(),
          maxInvestment: investorData.maxInvestment.toString(),
          preferredGeography: investorData.preferredGeography.join(", "),
        });
      }
    }
  }, [isAuthenticated, user, router]);

  const handleSave = () => {
    if (!investor) return;

    InvestorService.updateInvestorProfile(investor.id, {
      name: formData.name,
      type: formData.type,
      biography: formData.biography,
      minInvestment: parseInt(formData.minInvestment),
      maxInvestment: parseInt(formData.maxInvestment),
      preferredGeography: formData.preferredGeography
        .split(",")
        .map((g) => g.trim()),
    });

    setInvestor({
      ...investor,
      ...formData,
      minInvestment: parseInt(formData.minInvestment),
      maxInvestment: parseInt(formData.maxInvestment),
      preferredGeography: formData.preferredGeography
        .split(",")
        .map((g) => g.trim()),
    });

    setIsEditing(false);
    toast.success("Profile updated successfully");
  };

  if (!investor) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          No investor profile found
        </h2>
      </div>
    );
  }

  const typeOptions = [
    { value: "Angel Investor", label: "Angel Investor" },
    { value: "Venture Capital", label: "Venture Capital" },
    { value: "Private Equity", label: "Private Equity" },
    { value: "Corporate Investor", label: "Corporate Investor" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Investor Profile
          </h1>
          <p className="text-secondary-text">
            Manage your investment preferences and portfolio
          </p>
        </div>
        {!isEditing && (
          <Button onClick={() => setIsEditing(true)}>Edit Profile</Button>
        )}
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-lg bg-light-emerald flex items-center justify-center text-primary-emerald font-bold text-xl">
                {investor.name.slice(0, 2).toUpperCase()}
              </div>
              <div>
                <h2 className="text-xl font-semibold text-primary-text">
                  {investor.name}
                </h2>
                <p className="text-sm text-secondary-text">{investor.type}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm text-secondary-text">Profile Complete</p>
              <p className="text-lg font-semibold text-primary-text">
                {investor.profileCompleteness}%
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isEditing ? (
            <div className="space-y-4">
              <Input
                label="Name"
                value={formData.name}
                onChange={(e) =>
                  setFormData({ ...formData, name: e.target.value })
                }
              />
              <Select
                label="Investor Type"
                options={typeOptions}
                value={formData.type}
                onChange={(value) => setFormData({ ...formData, type: value })}
              />
              <Textarea
                label="Biography"
                value={formData.biography}
                onChange={(e) =>
                  setFormData({ ...formData, biography: e.target.value })
                }
                rows={4}
              />
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Minimum Investment (PKR)"
                  type="number"
                  value={formData.minInvestment}
                  onChange={(e) =>
                    setFormData({ ...formData, minInvestment: e.target.value })
                  }
                />
                <Input
                  label="Maximum Investment (PKR)"
                  type="number"
                  value={formData.maxInvestment}
                  onChange={(e) =>
                    setFormData({ ...formData, maxInvestment: e.target.value })
                  }
                />
              </div>
              <Input
                label="Preferred Geography (comma-separated)"
                value={formData.preferredGeography}
                onChange={(e) =>
                  setFormData({ ...formData, preferredGeography: e.target.value })
                }
                placeholder="e.g., Lahore, Islamabad, Karachi"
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
                <p className="text-sm text-secondary-text mb-1">Biography</p>
                <p className="text-primary-text">{investor.biography}</p>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm text-secondary-text mb-1">
                    Investment Range
                  </p>
                  <p className="text-lg font-semibold text-primary-text">
                    {investor.minInvestment.toLocaleString()} -{" "}
                    {investor.maxInvestment.toLocaleString()} PKR
                  </p>
                </div>
                <div>
                  <p className="text-sm text-secondary-text mb-1">
                    Preferred Geography
                  </p>
                  <p className="text-primary-text">
                    {investor.preferredGeography.join(", ")}
                  </p>
                </div>
              </div>
              <div>
                <p className="text-sm text-secondary-text mb-1">
                  Preferred Sectors
                </p>
                <div className="flex flex-wrap gap-2">
                  {investor.preferredSectors.map((sector: string) => (
                    <span
                      key={sector}
                      className="px-3 py-1 rounded-full bg-light-emerald text-primary-emerald text-sm"
                    >
                      {sector}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-sm text-secondary-text mb-1">
                  Preferred Stages
                </p>
                <div className="flex flex-wrap gap-2">
                  {investor.preferredStages.map((stage: BusinessStage) => (
                    <span
                      key={stage}
                      className="px-3 py-1 rounded-full bg-light-emerald text-primary-emerald text-sm capitalize"
                    >
                      {stage}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Portfolio */}
      {investor.portfolio && investor.portfolio.length > 0 && (
        <Card>
          <CardHeader>
            <h3 className="font-semibold text-primary-text">Portfolio</h3>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Business
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Sector
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      Investment
                    </th>
                    <th className="text-left py-2 px-3 text-sm font-medium text-secondary-text">
                      ROI
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {investor.portfolio.map((entry: any) => (
                    <tr key={entry.id} className="border-b border-border">
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {entry.businessName}
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {entry.sector}
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {entry.investmentAmount.toLocaleString()} PKR
                      </td>
                      <td className="py-2 px-3 text-sm text-primary-text">
                        {entry.roi}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
