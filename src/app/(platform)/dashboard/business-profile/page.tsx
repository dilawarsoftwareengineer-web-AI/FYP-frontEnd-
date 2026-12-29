"use client";

import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useMyBusiness, MY_BUSINESS_KEY } from "@/lib/hooks/use-my-business";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { BusinessProfile, BusinessProfileInput } from "@/lib/api/types";
import { PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { ErrorState, InlineAlert, LoadingBlock } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { SECTORS, validateBusiness } from "@/lib/validation";
import { SetupProgress } from "@/components/onboarding/setup-progress";
import { useBusinessSetup } from "@/components/onboarding/use-setup-steps";
import { readDraft, writeDraft } from "@/lib/drafts";
import { useAuth } from "@/providers/auth-provider";

// Owner name, CNIC and registration number are deliberately left out of the browser draft.
const DRAFT_FIELDS: (keyof BusinessProfileInput)[] = ["name", "sector", "year_established", "funding_sought", "business_type", "description", "city"];

function ProfileForm({ initial }: { initial: BusinessProfile | null }) {
  const qc = useQueryClient();
  const [baseline, setBaseline] = useState<BusinessProfileInput>(() => ({
    name: initial?.name ?? "",
    sector: initial?.sector ?? "",
    year_established: initial?.year_established ?? null,
    funding_sought: initial?.funding_sought ?? null,
    business_type: initial?.business_type ?? "startup",
    owner_cnic: initial?.owner_cnic ?? "",
    description: initial?.description ?? "",
    city: initial?.location ?? "",
    owner_name: initial?.owner_name ?? "",
    registration_number: initial?.registration_number ?? "",
  }));
  const draftKey = `business.${useAuth().user?.user_id}`;
  const [restored, setRestored] = useState(() => Object.keys(readDraft(draftKey)).length > 0);
  const [form, setForm] = useState<BusinessProfileInput>(() => ({ ...baseline, ...readDraft<BusinessProfileInput>(draftKey) }));
  useEffect(() => writeDraft(draftKey, form, baseline, DRAFT_FIELDS), [draftKey, form, baseline]);
  const setup = useBusinessSetup();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useMutation({
    mutationFn: (input: BusinessProfileInput) => businessApi.saveMe(input),
    onSuccess: (data) => {
      qc.setQueryData(MY_BUSINESS_KEY, data);
      setBaseline(form);
      setRestored(false);
      qc.invalidateQueries({ queryKey: ["business", "versions"] });
      toast.success("Profile saved. A new version was recorded.");
    },
    onError: (err) => {
      if (err instanceof ApiError && err.kind === "validation") setErrors(err.fieldErrors());
      toast.error(errorMessage(err));
    },
  });
  const set = <K extends keyof BusinessProfileInput>(k: K, v: BusinessProfileInput[K]) => setForm((f) => ({ ...f, [k]: v }));
  const num = (s: string) => (s === "" ? null : Number(s));

  const fields: (keyof BusinessProfileInput)[] = ["name", "sector", "year_established", "funding_sought", "owner_cnic", "owner_name", "registration_number", "city", "description"];
  const filled = fields.filter((k) => form[k] !== null && form[k] !== undefined && String(form[k]).trim() !== "").length;
  const pct = Math.round((filled / fields.length) * 100);
  const dirty = JSON.stringify(form) !== JSON.stringify(baseline);
  // A stored sector that is not in the list must still show as selected, not as "Select sector".
  const sectorOptions = !baseline.sector || SECTORS.includes(baseline.sector) ? SECTORS : [baseline.sector, ...SECTORS];
  const has = (k: keyof BusinessProfileInput) => String(form[k] ?? "").trim() !== "";
  // Required fields only, matching the asterisks in each section.
  const sections = [
    { id: "sec-company", title: "Company", done: has("name") && has("sector") && has("year_established") },
    { id: "sec-funding", title: "Funding", done: has("funding_sought") },
    { id: "sec-owner", title: "Owner identity", done: has("owner_cnic") },
  ];

  return (
    <>
      <PageHeader
        title="Business profile"
        description={
          <span className="tabular">
            Profile {pct}% complete · shown to investors and used for verification and matching.
          </span>
        }
        badge={initial ? <span className="flex items-center gap-2"><VerificationBadge badge={initial.badge} /><TierBadge tier={initial.tier} /></span> : undefined}
      />
      {setup && <SetupProgress steps={setup} current="identity" />}
      {restored && dirty && <InlineAlert tone="info" className="mb-4">Your unsaved changes from before the page reloaded are back. Save them or choose Discard.</InlineAlert>}
      <div className="lg:grid lg:grid-cols-[13rem_minmax(0,1fr)] lg:gap-6">
      <nav aria-label="Profile sections" className="mb-4 lg:mb-0">
        <ol className="flex flex-wrap gap-x-4 lg:sticky lg:top-4 lg:flex-col lg:gap-1">
          {sections.map((s, i) => (
            <li key={s.id}>
              <a href={`#${s.id}`} className="flex min-h-11 items-center gap-2 rounded-md px-2 text-sm text-ink hover:bg-hover">
                <span aria-hidden className="tabular text-muted">{i + 1}</span>
                <span className="font-medium">{s.title}</span>
                <span className="text-xs text-muted">{s.done ? "Complete" : "To do"}</span>
              </a>
            </li>
          ))}
        </ol>
      </nav>
      <form
        noValidate
        aria-label="Business profile"
        onSubmit={(e) => {
          e.preventDefault();
          const errs = validateBusiness(form, true);
          setErrors(errs);
          if (Object.keys(errs).length) {
            const first = Object.keys(errs)[0];
            requestAnimationFrame(() => document.querySelector<HTMLElement>(`[name="${first}"]`)?.focus());
            return;
          }
          save.mutate({ ...form, owner_cnic: form.owner_cnic.trim() });
        }}
      >
        <div className="space-y-4 pb-4">
          <Card id="sec-company" aria-labelledby="sec-company-title">
            <CardHeader titleId="sec-company-title" title="Company" description="Fields marked * are required." />
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <Input name="name" label="Business name" required value={form.name} onChange={(e) => set("name", e.target.value)} error={errors.name} autoComplete="organization" />
              <Select name="sector" label="Sector" required placeholder="Select sector" options={sectorOptions.map((s) => ({ value: s, label: s }))} value={form.sector} onChange={(e) => set("sector", e.target.value)} error={errors.sector} />
              <Select
                name="business_type"
                label="Business type"
                options={[{ value: "startup", label: "Startup" }, { value: "established", label: "Established business" }]}
                value={form.business_type}
                onChange={(e) => set("business_type", e.target.value as BusinessProfileInput["business_type"])}
              />
              <Input name="year_established" label="Year established" required type="number" inputMode="numeric" numeric value={form.year_established ?? ""} onChange={(e) => set("year_established", num(e.target.value))} error={errors.year_established} />
              <Input name="city" label="City" optional value={form.city ?? ""} onChange={(e) => set("city", e.target.value)} autoComplete="address-level2" />
              <div className="sm:col-span-2">
                <Textarea name="description" label="Description" optional rows={5} value={form.description ?? ""} onChange={(e) => set("description", e.target.value)} placeholder="What the business does, its customers and what the funding is for." />
              </div>
            </CardContent>
          </Card>
          <Card id="sec-funding" aria-labelledby="sec-funding-title">
            <CardHeader titleId="sec-funding-title" title="Funding" />
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <Input name="funding_sought" label="Funding sought" prefix="PKR" required type="number" inputMode="numeric" numeric min={0} value={form.funding_sought ?? ""} onChange={(e) => set("funding_sought", num(e.target.value))} error={errors.funding_sought} />
            </CardContent>
          </Card>
          <Card id="sec-owner" aria-labelledby="sec-owner-title">
            <CardHeader titleId="sec-owner-title" title="Owner identity" description="These details are compared with your uploaded documents. The owner CNIC is masked wherever other users can see the profile." />
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <Input name="owner_name" label="Owner name" optional hint="As written on the CNIC" value={form.owner_name ?? ""} onChange={(e) => set("owner_name", e.target.value)} error={errors.owner_name} autoComplete="name" />
              <Input name="registration_number" label="Registration number" optional hint="As written on the registration certificate" value={form.registration_number ?? ""} onChange={(e) => set("registration_number", e.target.value)} error={errors.registration_number} autoComplete="off" />
              <Input
                name="owner_cnic"
                label="Owner CNIC"
                required
                placeholder="12345-1234567-1"
                hint="Format 12345-1234567-1"
                value={form.owner_cnic ?? ""}
                onChange={(e) => set("owner_cnic", e.target.value)}
                error={errors.owner_cnic}
                autoComplete="off"
              />
            </CardContent>
          </Card>
        </div>
        <div className="sticky bottom-0 z-10 flex flex-wrap items-center justify-end gap-3 rounded-t-lg border border-border bg-surface px-4 py-3 shadow-sm sm:px-5">
          <p className="mr-auto text-sm text-muted" aria-live="polite">{dirty ? "You have unsaved changes." : "All changes saved."}</p>
          <Button type="button" variant="secondary" disabled={!dirty || save.isPending} onClick={() => { setForm(baseline); setErrors({}); }}>
            Discard
          </Button>
          <Button type="submit" loading={save.isPending} loadingLabel="Saving">Save changes</Button>
        </div>
      </form>
      </div>
    </>
  );
}

export default function BusinessProfilePage() {
  const biz = useMyBusiness();
  if (biz.isPending || biz.isError) {
    return (
      <>
        <PageHeader title="Business profile" description="Shown to investors and used for verification and matching." />
        {biz.isPending ? <LoadingBlock rows={6} label="Loading profile" /> : <ErrorState title="Could not load your business profile" error={biz.error} onRetry={() => biz.refetch()} />}
      </>
    );
  }
  return <ProfileForm key={biz.data?.business_id ?? "new"} initial={biz.data ?? null} />;
}
