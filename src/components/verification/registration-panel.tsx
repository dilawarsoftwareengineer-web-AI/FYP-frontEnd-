"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { trustApi, type Registration, type TrustCase } from "@/lib/api/trust";
import { errorMessage } from "@/lib/api/client";
import { StatusBadge } from "@/components/shared/misc";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { fieldClasses, FieldHint, FieldLabel } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { formatDateTime, humanize } from "@/lib/utils";
import { Ts2Preview } from "./ts2-preview";

const options = (values: string[]) => values.map((v) => ({ value: v, label: humanize(v) }));
const LEGAL_FORMS = options(["private_limited", "public_limited", "single_member_company", "llp", "association_of_persons", "sole_proprietor", "other"]);
const TAXPAYER_TYPES = [
  { value: "company", label: "Company" },
  { value: "aop", label: "Association of persons" },
  { value: "individual", label: "Individual proprietor" },
];

function Text({ id, label, value, onChange, hint, type = "text" }: { id: string; label: string; value: string; onChange: (v: string) => void; hint?: string; type?: string }) {
  return (
    <div>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <input id={id} type={type} className={fieldClasses} value={value} onChange={(e) => onChange(e.target.value)} />
      {hint && <FieldHint>{hint}</FieldHint>}
    </div>
  );
}

function RegistrationForm({ saved }: { saved: Registration }) {
  const qc = useQueryClient();
  const initial = {
    legal_form: saved.legal_form ?? "",
    taxpayer_type: saved.taxpayer_type ?? "",
    legal_name: saved.legal_name ?? "",
    trading_name: saved.trading_name ?? "",
    registration_number: saved.registration_number ?? "",
    registration_authority: saved.registration_authority ?? "",
    incorporation_date: saved.incorporation_date ?? "",
    ntn_number: saved.ntn_number ?? "",
    registration_in_progress: saved.registration_in_progress,
  };
  const [form, setForm] = useState(initial);
  const dirty = JSON.stringify(form) !== JSON.stringify(initial);
  const set = <K extends keyof typeof form>(key: K) => (value: (typeof form)[K]) => setForm((f) => ({ ...f, [key]: value }));
  const individual = form.taxpayer_type === "individual";
  const save = useMutation({
    mutationFn: () => {
      const { ntn_number, incorporation_date, ...rest } = form;
      return trustApi.saveRegistration({
        ...rest,
        incorporation_date: incorporation_date || null,
        ...(individual ? {} : { ntn_number }),
      });
    },
    onSuccess: () => {
      toast.success("Registration and tax details saved.");
      void qc.invalidateQueries({ queryKey: ["trust"] });
      void qc.invalidateQueries({ queryKey: ["verification"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Select label="Legal form" value={form.legal_form} placeholder="Choose" options={LEGAL_FORMS} onChange={(e) => set("legal_form")(e.target.value)} />
        <Select label="Taxpayer type" value={form.taxpayer_type} placeholder="Choose" options={TAXPAYER_TYPES} onChange={(e) => set("taxpayer_type")(e.target.value)} />
        <Text id="reg-legal-name" label="Registered legal name" value={form.legal_name} onChange={set("legal_name")} />
        <Text id="reg-trading-name" label="Trading name" value={form.trading_name} onChange={set("trading_name")} />
        <Text id="reg-number" label="Registration or incorporation number" value={form.registration_number} onChange={set("registration_number")} />
        <Text id="reg-authority" label="Registration authority" value={form.registration_authority} onChange={set("registration_authority")} />
        <Text id="reg-date" type="date" label="Incorporation date" value={form.incorporation_date} onChange={set("incorporation_date")} />
        {individual ? (
          <p className="text-sm text-ink">A proprietor is identified to FBR by CNIC. We use the one on your profile {saved.masked_cnic ?? ""} and keep it private.</p>
        ) : (
          <Text id="reg-ntn" label="NTN" value={form.ntn_number} onChange={set("ntn_number")} hint="7 digits, optionally a check digit (1234567-8). A valid format is not a confirmation." />
        )}
      </div>
      <label className="flex items-center gap-2 text-sm text-ink">
        <input type="checkbox" checked={form.registration_in_progress} onChange={(e) => set("registration_in_progress")(e.target.checked)} />
        Registration is still in progress
      </label>
      <div className="flex gap-2">
        <Button type="submit" size="sm" loading={save.isPending} disabled={!dirty}>Save details</Button>
        <Button type="button" size="sm" variant="ghost" disabled={!dirty} onClick={() => setForm(initial)}>Cancel</Button>
      </div>
    </form>
  );
}

function ExemptionRequest({ data }: { data: TrustCase }) {
  const qc = useQueryClient();
  const [basis, setBasis] = useState("");
  const request = useMutation({
    mutationFn: () => trustApi.requestExemption(basis),
    onSuccess: () => {
      toast.success("Request sent to an administrator.");
      setBasis("");
      void qc.invalidateQueries({ queryKey: ["trust"] });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const current = data.exemption;
  return (
    <div className="space-y-2">
      <p className="text-sm font-medium text-ink">No tax return to file yet?</p>
      {current && (
        <p className="text-sm text-ink">
          Exemption {current.status}{current.next_check ? `, to be checked again on ${current.next_check}` : ""}. {current.decision_reason}
        </p>
      )}
      {current?.status !== "requested" && current?.status !== "approved" && (
        <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); request.mutate(); }}>
          <Textarea label="Why no return applies" value={basis} onChange={(e) => setBasis(e.target.value)} hint="At least 20 characters. A reviewer decides." />
          <Button type="submit" size="sm" variant="secondary" loading={request.isPending} disabled={basis.trim().length < 20}>Ask for an exemption</Button>
        </form>
      )}
    </div>
  );
}

export function RegistrationPanel() {
  const q = useQuery({ queryKey: ["trust", "mine"], queryFn: () => trustApi.mine(), retry: false });
  // A business without a profile has nothing to show here yet.
  if (!q.data) return null;
  const data = q.data;
  return (
    <>
      <Card aria-labelledby="reg-title">
        <CardHeader titleId="reg-title" title="Registration and taxpayer details" description="Used for the SECP and FBR checks an administrator makes on the official portals." />
        <CardContent className="space-y-4">
          <RegistrationForm key={JSON.stringify(data.registration)} saved={data.registration} />
          <p className="text-sm text-muted">The results below feed the proposed score only. They do not change your live badge or score.</p>
          <ul className="divide-y divide-border rounded-lg border border-border">
            {data.checks.map((c) => (
              <li key={c.kind} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-sm">
                <span className="text-ink">
                  {c.name}
                  {c.basis && <span className="block text-xs text-muted">{c.basis}{c.observed_at ? `, ${formatDateTime(c.observed_at)}` : ""}</span>}
                </span>
                <StatusBadge status={c.state === "confirmed" ? "verified" : c.state === "mismatch" ? "rejected" : "draft"} label={humanize(c.state)} />
              </li>
            ))}
          </ul>
          {data.preview_enabled && <ExemptionRequest data={data} />}
        </CardContent>
      </Card>
      {data.assessment && <Ts2Preview result={data.assessment} />}
    </>
  );
}
