"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { investorApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { InvestorProfile, InvestorProfileInput } from "@/lib/api/types";
import { SECTORS, STAGES, validateInvestor } from "@/lib/validation";
import { PageHeader } from "@/components/shared/misc";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { cn, humanize } from "@/lib/utils";
import { SetupProgress } from "@/components/onboarding/setup-progress";
import { investorSetup } from "@/components/onboarding/use-setup-steps";
import { readDraft, writeDraft } from "@/lib/drafts";
import { useAuth } from "@/providers/auth-provider";

function MultiCheck({ legend, options, value, onChange, error }: { legend: string; options: string[]; value: string[]; onChange: (v: string[]) => void; error?: string }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium text-ink">{legend} <span className="font-normal text-muted">({value.length} selected)</span></legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => {
          const on = value.includes(o);
          return (
            <label key={o} className={cn("inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-md border px-3 text-sm has-[:focus-visible]:ring-3 has-[:focus-visible]:ring-primary/25", on ? "border-primary bg-primary-subtle text-ink" : "border-border-strong text-ink-2 hover:bg-hover")}>
              <input type="checkbox" className="size-4 accent-[var(--color-primary)]" checked={on} onChange={() => onChange(on ? value.filter((x) => x !== o) : [...value, o])} />
              {humanize(o)}
            </label>
          );
        })}
      </div>
      {error && <p role="alert" data-field-error tabIndex={-1} className="mt-1.5 text-sm text-danger">{error}</p>}
    </fieldset>
  );
}

function Form({ initial }: { initial: InvestorProfile | null }) {
  const qc = useQueryClient();
  const [saved, setSaved] = useState<InvestorProfileInput>(() => ({
    display_name: initial?.display_name ?? "",
    sectors: initial?.sectors ?? [],
    stages: initial?.stages ?? [],
    ticket_min: initial?.ticket_min ?? null,
    ticket_max: initial?.ticket_max ?? null,
    visibility: initial?.visibility ?? "verified_businesses",
    organization: initial?.organization ?? "",
    interest_text: initial?.interest_text ?? "",
    bio: initial?.bio ?? "",
  }));
  const draftKey = `investor.${useAuth().user?.user_id}`;
  const [f, setF] = useState<InvestorProfileInput>(() => ({ ...saved, ...readDraft<InvestorProfileInput>(draftKey) }));
  useEffect(() => writeDraft(draftKey, f, saved, Object.keys(saved) as (keyof InvestorProfileInput)[]), [draftKey, f, saved]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useMutation({
    mutationFn: (x: InvestorProfileInput) => investorApi.saveMe(x),
    onSuccess: (d, sent) => {
      setSaved(sent);
      qc.setQueryData(["investor", "me"], d);
      qc.invalidateQueries({ queryKey: ["recommendations"] });
      toast.success("Preferences saved. Recommendations will refresh.");
    },
    onError: (e) => {
      if (e instanceof ApiError && e.kind === "validation") setErrors(e.fieldErrors());
      toast.error(errorMessage(e));
    },
  });
  const num = (s: string) => (s === "" ? null : Number(s));
  const dirty = JSON.stringify(f) !== JSON.stringify(saved);
  return (
    <form
      noValidate
      className="space-y-6 pb-4"
      onSubmit={(e) => {
        e.preventDefault();
        const errs = validateInvestor(f);
        setErrors(errs);
        if (!Object.keys(errs).length) save.mutate(f);
        else document.querySelector<HTMLElement>("[aria-invalid='true'], [data-field-error]")?.focus();
      }}
    >
      <fieldset disabled={save.isPending} className="space-y-6">
        <Card aria-labelledby="ip-match-title">
          <CardHeader titleId="ip-match-title" title="What you invest in" description="Used by the recommendation engine. Changes take effect on the next refresh." />
          <CardContent className="space-y-6">
            <MultiCheck legend="Sectors" options={SECTORS} value={f.sectors} onChange={(v) => setF({ ...f, sectors: v })} error={errors.sectors} />
            <MultiCheck legend="Stages" options={STAGES} value={f.stages} onChange={(v) => setF({ ...f, stages: v })} error={errors.stages} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Minimum ticket" prefix="PKR" numeric inputMode="numeric" type="number" required value={f.ticket_min ?? ""} onChange={(e) => setF({ ...f, ticket_min: num(e.target.value) })} error={errors.ticket_min} />
              <Input label="Maximum ticket" prefix="PKR" numeric inputMode="numeric" type="number" required value={f.ticket_max ?? ""} onChange={(e) => setF({ ...f, ticket_max: num(e.target.value) })} error={errors.ticket_max} />
            </div>
            <Textarea
              label="Interests"
              optional
              hint="Keywords used for matching."
              value={f.interest_text ?? ""}
              onChange={(e) => setF({ ...f, interest_text: e.target.value })}
              placeholder="For example: B2B logistics software"
            />
          </CardContent>
        </Card>
        <Card aria-labelledby="ip-profile-title">
          <CardHeader titleId="ip-profile-title" title="Public profile" description="What verified businesses see about you." />
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input label="Display name" required value={f.display_name} onChange={(e) => setF({ ...f, display_name: e.target.value })} error={errors.display_name} />
              <Input label="Organisation" optional value={f.organization ?? ""} onChange={(e) => setF({ ...f, organization: e.target.value })} />
            </div>
            <Select
              label="Profile visibility"
              options={[
                { value: "verified_businesses", label: "Visible to verified businesses" },
                { value: "hidden", label: "Hidden" },
              ]}
              value={f.visibility}
              onChange={(e) => setF({ ...f, visibility: e.target.value })}
            />
            <Textarea label="Bio" optional value={f.bio ?? ""} onChange={(e) => setF({ ...f, bio: e.target.value })} placeholder="What you look for in a business." />
          </CardContent>
        </Card>
      </fieldset>
      <div className="sticky bottom-0 z-10 -mx-4 flex flex-wrap items-center justify-end gap-3 border-t border-border bg-surface px-4 py-3 sm:mx-0 sm:rounded-lg sm:border">
        <p className="mr-auto text-sm text-muted" aria-live="polite">{dirty ? "You have unsaved changes." : "All changes saved."}</p>
        <Button variant="secondary" disabled={!dirty || save.isPending} onClick={() => { setF(saved); setErrors({}); }}>Cancel</Button>
        <Button type="submit" loading={save.isPending} loadingLabel="Saving">Save changes</Button>
      </div>
    </form>
  );
}

export default function InvestorProfilePage() {
  const q = useQuery({
    queryKey: ["investor", "me"],
    queryFn: async () => {
      try {
        return await investorApi.me();
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }
    },
  });
  return (
    <>
      <PageHeader title="Investment preferences" description="Your sectors, stages and ticket size drive your recommendations." />
      <QueryState query={q} loadingRows={6} errorTitle="Could not load your preferences">{(d) => (
        <>
          <SetupProgress steps={investorSetup(d)} current="identity" />
          <Form key={d?.investor_id ?? "new"} initial={d} />
        </>
      )}</QueryState>
    </>
  );
}
