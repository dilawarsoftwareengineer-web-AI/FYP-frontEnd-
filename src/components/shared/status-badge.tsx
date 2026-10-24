import { VerificationStatus, ReviewStatus, RiskCategory, BusinessTier } from "@/types/domain";
import { Badge } from "@/components/ui/badge";
import { CheckCircle, Clock, AlertCircle, XCircle, Loader2 } from "lucide-react";

interface StatusBadgeProps {
  status: VerificationStatus | ReviewStatus | RiskCategory | BusinessTier;
  type: "verification" | "review" | "risk" | "tier";
}

export function StatusBadge({ status, type }: StatusBadgeProps) {
  const getStatusConfig = () => {
    switch (type) {
      case "verification":
        switch (status) {
          case "verified":
            return { label: "Verified", variant: "success" as const, icon: CheckCircle };
          case "pending":
          case "in_review":
            return { label: "In Review", variant: "warning" as const, icon: Clock };
          case "needs_attention":
            return { label: "Needs Attention", variant: "warning" as const, icon: AlertCircle };
          case "rejected":
            return { label: "Rejected", variant: "error" as const, icon: XCircle };
          default:
            return { label: "Not Submitted", variant: "default" as const, icon: null };
        }
      case "review":
        switch (status) {
          case "published":
            return { label: "Published", variant: "success" as const, icon: CheckCircle };
          case "pending":
            return { label: "Pending", variant: "warning" as const, icon: Clock };
          case "rejected":
            return { label: "Rejected", variant: "error" as const, icon: XCircle };
          default:
            return { label: "Unknown", variant: "default" as const, icon: null };
        }
      case "risk":
        switch (status) {
          case "low":
            return { label: "Low Risk", variant: "success" as const, icon: null };
          case "moderate":
            return { label: "Moderate Risk", variant: "warning" as const, icon: null };
          case "high":
            return { label: "High Risk", variant: "error" as const, icon: null };
          default:
            return { label: "Unknown", variant: "default" as const, icon: null };
        }
      case "tier":
        switch (status) {
          case "tier_1":
            return { label: "Tier 1", variant: "emerald" as const, icon: null };
          case "tier_2":
            return { label: "Tier 2", variant: "info" as const, icon: null };
          case "tier_3":
            return { label: "Tier 3", variant: "default" as const, icon: null };
          default:
            return { label: "Unknown", variant: "default" as const, icon: null };
        }
    }
  };

  const config = getStatusConfig();
  const Icon = config.icon;

  return (
    <Badge variant={config.variant} className="gap-1.5">
      {Icon && <Icon className="w-3 h-3" />}
      {config.label}
    </Badge>
  );
}
