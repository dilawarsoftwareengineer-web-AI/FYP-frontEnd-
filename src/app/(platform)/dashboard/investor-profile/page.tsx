"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { investorApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import type { InvestorProfile, InvestorProfileInput } from "@/lib/api/types";
import { SECTORS, STAGES, validateInvestor } from "@/lib/validation";
import { PageHeader } from "@/components/shared/misc";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { cn, humanize } from "@/lib/utils";

function MultiCheck({ legend, options, value, onChange, error }: { legend: string; options: string[]; value: string[]; onChange: (v: string[]) => void; error?: string }) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => {
          const on = value.includes(o);
          return (
            <label key={o} className={cn("cursor-pointer rounded-md border px-3 py-1.5 text-sm", on ? "border-primary bg-primary/5 text-primary" : "border-border")}>
              <input type="checkbox" className="sr-only" checked={on} onChange={() => onChange(on ? value.filter((x) => x !== o) : [...value, o])} />
              {humanize(o)}
            </label>
          );
        })}
      </div>
      {error && <p role="alert" className="mt-1 text-sm text-danger">{error}</p>}
    </fieldset>
  );
}

function Form({ initial }: { initial: InvestorProfile | null }) {
  const qc = useQueryClient();
  const [f, setF] = useState<InvestorProfileInput>({
    display_name: initial?.display_name ?? "",
    sectors: initial?.sectors ?? [],
    stages: initial?.stages ?? [],
    ticket_min: initial?.ticket_min ?? null,
    ticket_max: initial?.ticket_max ?? null,
    visibility: initial?.visibility ?? "verified_businesses",
    organization: initial?.organization ?? "",
    interest_text: initial?.interest_text ?? "",
    bio: initial?.bio ?? "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const save = useMutation({
    mutationFn: (x: InvestorProfileInput) => investorApi.saveMe(x),
    onSuccess: (d) => {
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
  return (
    <form
      noValidate
      onSubmit={(e) => {
        e.preventDefault();
        const errs = validateInvestor(f);
        setErrors(errs);
        if (!Object.keys(errs).length) save.mutate(f);
      }}
    >
      <Card>
        <CardHeader title="Investment preferences" description="Used by the recommendation engine. Changes take effect on the next refresh." />
        <CardContent className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Input label="Display name" required value={f.display_name} onChange={(e) => setF({ ...f, display_name: e.target.value })} error={errors.display_name} />
            <Select
              label="Profile visibility"
              options={[
                { value: "verified_businesses", label: "Visible to verified businesses" },
                { value: "hidden", label: "Hidden" },
              ]}
              value={f.visibility}
              onChange={(e) => setF({ ...f, visibility: e.target.value })}
            />
            <Input label="Minimum ticket (PKR)" type="number" required value={f.ticket_min ?? ""} onChange={(e) => setF({ ...f, ticket_min: num(e.target.value) })} error={errors.ticket_min} />
            <Input label="Maximum ticket (PKR)" type="number" required value={f.ticket_max ?? ""} onChange={(e) => setF({ ...f, ticket_max: num(e.target.value) })} error={errors.ticket_max} />
          </div>
          <MultiCheck legend="Sectors" options={SECTORS} value={f.sectors} onChange={(v) => setF({ ...f, sectors: v })} error={errors.sectors} />
          <MultiCheck legend="Stages" options={STAGES} value={f.stages} onChange={(v) => setF({ ...f, stages: v })} error={errors.stages} />
          <Input label="Organisation" value={f.organization ?? ""} onChange={(e) => setF({ ...f, organization: e.target.value })} />
          <Textarea label="Interests (used for matching)" value={f.interest_text ?? ""} onChange={(e) => setF({ ...f, interest_text: e.target.value })} placeholder="Keywords describing the businesses you want to see, e.g. B2B logistics software." />
          <Textarea label="Bio" value={f.bio ?? ""} onChange={(e) => setF({ ...f, bio: e.target.value })} placeholder="What you look for in a business." />
        </CardContent>
        <CardFooter className="flex justify-end">
          <Button type="submit" loading={save.isPending}>Save changes</Button>
        </CardFooter>
      </Card>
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
      <PageHeader title="Investment Preferences" description="Your sectors, stages and ticket size drive your recommendations." />
      <QueryState query={q} loadingRows={5}>{(d) => <Form key={d?.investor_id ?? "new"} initial={d} />}</QueryState>
    </>
  );
}
