"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useMyBusiness, MY_BUSINESS_KEY } from "@/lib/hooks/use-my-business";
import { businessApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { BusinessProfile, BusinessProfileInput } from "@/lib/api/types";
import { PageHeader, TierBadge, VerificationBadge } from "@/components/shared/misc";
import { ErrorState, LoadingBlock } from "@/components/shared/states";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { SECTORS, validateBusiness } from "@/lib/validation";

function ProfileForm({ initial }: { initial: BusinessProfile | null }) {
  const qc = useQueryClient();
  const [form, setForm] = useState<BusinessProfileInput>({
    name: initial?.name ?? "",
    sector: initial?.sector ?? "",
    year_established: initial?.year_established ?? null,
    funding_sought: initial?.funding_sought ?? null,
    business_type: initial?.business_type ?? "startup",
    owner_cnic: initial?.owner_cnic ?? "",
    description: initial?.description ?? "",
    city: initial?.location ?? "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useMutation({
    mutationFn: (input: BusinessProfileInput) => businessApi.saveMe(input),
    onSuccess: (data) => {
      qc.setQueryData(MY_BUSINESS_KEY, data);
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

  return (
    <form
      noValidate
      onSubmit={(e) => {
        e.preventDefault();
        const errs = validateBusiness(form, true);
        setErrors(errs);
        if (Object.keys(errs).length) return;
        save.mutate({ ...form, owner_cnic: form.owner_cnic.trim() });
      }}
    >
      <Card>
        <CardHeader
          title="Company details"
          description="Fields marked * are required. The owner CNIC is masked wherever other users can see the profile."
          actions={initial ? <><VerificationBadge badge={initial.badge} /><TierBadge tier={initial.tier} /></> : undefined}
        />
        <CardContent className="grid gap-4 sm:grid-cols-2">
          <Input label="Business name" required value={form.name} onChange={(e) => set("name", e.target.value)} error={errors.name} />
          <Select label="Sector" required placeholder="Select sector" options={SECTORS.map((s) => ({ value: s, label: s }))} value={form.sector} onChange={(e) => set("sector", e.target.value)} error={errors.sector} />
          <Input label="Year established" required type="number" inputMode="numeric" value={form.year_established ?? ""} onChange={(e) => set("year_established", num(e.target.value))} error={errors.year_established} />
          <Input label="Funding sought (PKR)" required type="number" inputMode="numeric" min={0} value={form.funding_sought ?? ""} onChange={(e) => set("funding_sought", num(e.target.value))} error={errors.funding_sought} />
          <Select
            label="Business type"
            options={[{ value: "startup", label: "Startup" }, { value: "established", label: "Established business" }]}
            value={form.business_type}
            onChange={(e) => set("business_type", e.target.value as BusinessProfileInput["business_type"])}
          />
          <Input
            label="Owner CNIC"
            required
            placeholder="12345-1234567-1"
            value={form.owner_cnic ?? ""}
            onChange={(e) => set("owner_cnic", e.target.value)}
            error={errors.owner_cnic}
            autoComplete="off"
          />
          <Input label="City" value={form.city ?? ""} onChange={(e) => set("city", e.target.value)} />
          <div className="sm:col-span-2">
            <Textarea label="Description" value={form.description ?? ""} onChange={(e) => set("description", e.target.value)} placeholder="What the business does, its customers and what the funding is for." />
          </div>
        </CardContent>
        <CardFooter className="flex justify-end">
          <Button type="submit" loading={save.isPending}>Save changes</Button>
        </CardFooter>
      </Card>
    </form>
  );
}

export default function BusinessProfilePage() {
  const biz = useMyBusiness();
  return (
    <>
      <PageHeader title="Business Profile" description="This information is shown to investors and used for verification and matching." />
      {biz.isPending ? <LoadingBlock rows={5} /> : biz.isError ? <ErrorState error={biz.error} onRetry={() => biz.refetch()} /> : <ProfileForm key={biz.data?.business_id ?? "new"} initial={biz.data ?? null} />}
    </>
  );
}
