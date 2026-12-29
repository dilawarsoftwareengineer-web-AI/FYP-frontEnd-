"use client";

import { useQuery } from "@tanstack/react-query";
import { businessApi, verificationApi } from "@/lib/api/endpoints";
import type { InvestorProfile } from "@/lib/api/types";
import { useMyBusiness } from "@/lib/hooks/use-my-business";
import type { SetupStep } from "./setup-progress";

/** The three uploads the Verified badge is scored on. */
const BADGE_DOCS = ["registration", "tax", "cnic"];

/** Business onboarding, derived from saved records. Null until they have loaded. */
export function useBusinessSetup(): SetupStep[] | null {
  const biz = useMyBusiness();
  const id = biz.data?.business_id;
  const financials = useQuery({ queryKey: ["business", "financials"], queryFn: () => businessApi.financials(), enabled: !!id });
  const verification = useQuery({ queryKey: ["verification", "status"], queryFn: () => verificationApi.status(), enabled: !!id });
  if (biz.data === undefined || (id && (!financials.data || !verification.data))) return null;
  const b = biz.data;
  const uploaded = new Set((verification.data?.documents ?? []).map((d) => d.doc_type as string));
  const profile = "/dashboard/business-profile";
  const steps: SetupStep[] = [
    { key: "account", label: "Account", href: "/dashboard/settings", done: true },
    { key: "identity", label: "Identity", href: `${profile}#sec-company`, done: !!(b?.name && b.year_established && b.owner_cnic) },
    { key: "industry", label: "Industry and location", href: `${profile}#sec-company`, done: !!(b?.sector && b.location) },
    { key: "financials", label: "Financials", href: "/dashboard/financials", done: (financials.data?.length ?? 0) > 0 },
    { key: "funding", label: "Funding needs", href: `${profile}#sec-funding`, done: b?.funding_sought != null },
    { key: "documents", label: "Documents", href: "/dashboard/verification", done: BADGE_DOCS.every((t) => uploaded.has(t)) },
  ];
  steps.push({ key: "preview", label: "Preview", href: id ? `/dashboard/businesses/${id}` : profile, done: steps.every((s) => s.done) });
  return steps;
}

export function investorSetup(p: InvestorProfile | null): SetupStep[] {
  const form = "/dashboard/investor-profile";
  const steps: SetupStep[] = [
    { key: "identity", label: "Identity", href: form, done: !!p?.display_name },
    { key: "sectors", label: "Sectors", href: form, done: !!p?.sectors?.length },
    { key: "amount", label: "Amount range", href: form, done: p?.ticket_min != null && p?.ticket_max != null },
    { key: "stage", label: "Stage", href: form, done: !!p?.stages?.length },
  ];
  steps.push({ key: "recommendations", label: "Recommendations", href: "/dashboard", done: steps.every((s) => s.done) });
  return steps;
}
