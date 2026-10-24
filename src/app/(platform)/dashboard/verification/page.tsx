"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { BusinessService } from "@/features/business-profile/services/business.service";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/shared/status-badge";
import { ScoreIndicator } from "@/components/shared/score-indicator";
import { Upload, CheckCircle, Clock, AlertCircle } from "lucide-react";
import { toast } from "sonner";

export default function VerificationPage() {
  const { user, isAuthenticated } = useAuth();
  const router = useRouter();
  const [business, setBusiness] = useState<any>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
      return;
    }

    if (user?.role === "business") {
      const businessData = BusinessService.getBusinessByUserId(user.id);
      if (businessData) {
        setBusiness(businessData);
      }
    }
  }, [isAuthenticated, user, router]);

  const handleUpload = (type: string) => {
    toast.success(`Document upload simulated for ${type}`);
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

  const documents = [
    { type: "Business Registration Certificate", status: "verified" },
    { type: "Tax Certificate", status: "verified" },
    { type: "Owner Identity Document (CNIC)", status: "verified" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">
          Document Verification
        </h1>
        <p className="text-secondary-text">
          Upload and manage your business verification documents
        </p>
      </div>

      {/* Trust Score Card */}
      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Trust Score</h3>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-6">
            <ScoreIndicator score={business.trustScore} size="lg" />
            <div className="flex-1 space-y-3">
              <div className="flex justify-between text-sm">
                <span className="text-secondary-text">Document Completeness</span>
                <span className="text-primary-text font-medium">90%</span>
              </div>
              <div className="h-2 bg-border rounded-full overflow-hidden">
                <div className="h-full bg-primary-emerald w-[90%]" />
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-secondary-text">Profile Consistency</span>
                <span className="text-primary-text font-medium">85%</span>
              </div>
              <div className="h-2 bg-border rounded-full overflow-hidden">
                <div className="h-full bg-primary-emerald w-[85%]" />
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-secondary-text">Financial Completeness</span>
                <span className="text-primary-text font-medium">80%</span>
              </div>
              <div className="h-2 bg-border rounded-full overflow-hidden">
                <div className="h-full bg-primary-emerald w-[80%]" />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Verification Status */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-primary-text">Verification Status</h3>
            <StatusBadge status={business.verificationStatus} type="verification" />
          </div>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-secondary-text mb-4">
            {business.verificationStatus === "verified"
              ? "All documents have been verified successfully"
              : business.verificationStatus === "in_review"
              ? "Your documents are currently under review"
              : "Upload required documents to complete verification"}
          </p>
        </CardContent>
      </Card>

      {/* Document Upload */}
      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Required Documents</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {documents.map((doc) => (
              <div
                key={doc.type}
                className="flex items-center justify-between p-4 border border-border rounded-lg"
              >
                <div className="flex items-center gap-3">
                  {doc.status === "verified" ? (
                    <CheckCircle className="w-5 h-5 text-success" />
                  ) : doc.status === "pending" ? (
                    <Clock className="w-5 h-5 text-warning" />
                  ) : (
                    <AlertCircle className="w-5 h-5 text-error" />
                  )}
                  <div>
                    <p className="text-sm font-medium text-primary-text">
                      {doc.type}
                    </p>
                    <p className="text-xs text-secondary-text">
                      {doc.status === "verified"
                        ? "Verified"
                        : doc.status === "pending"
                        ? "Pending review"
                        : "Not submitted"}
                    </p>
                  </div>
                </div>
                {doc.status !== "verified" && (
                  <Button size="sm" onClick={() => handleUpload(doc.type)}>
                    <Upload className="w-4 h-4 mr-2" />
                    Upload
                  </Button>
                )}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
