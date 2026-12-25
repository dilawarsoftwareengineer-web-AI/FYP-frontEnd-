"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Briefcase, Building2 } from "lucide-react";
import { InlineAlert } from "@/components/shared/states";
import { PasswordChecklist, PasswordField } from "../_components/password-field";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { authApi } from "@/lib/api/endpoints";
import { cn, passwordIssues } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";

type RegRole = "business" | "investor";

export default function RegisterPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [role, setRole] = useState<RegRole>("business");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Preselect role from marketing CTAs (?role=investor|business).
    const r = new URLSearchParams(window.location.search).get("role");
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read role from URL once on mount
    if (r === "investor" || r === "business") setRole(r);
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.email = "Enter a valid email address.";
    const issues = passwordIssues(password);
    if (issues.length) errs.password = `Password needs ${issues.join(", ")}.`;
    if (password !== confirm) errs.confirm = "Passwords do not match.";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setLoading(true);
    try {
      await authApi.register(email.trim(), password, role);
      await login(email.trim(), password);
      router.replace(role === "business" ? "/dashboard/business-profile" : "/dashboard/investor-profile");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) setErrors({ email: "An account with this email already exists." });
      else if (err instanceof ApiError && err.kind === "validation") setErrors({ form: err.message, ...err.fieldErrors() });
      else setErrors({ form: err instanceof Error ? err.message : "Registration failed." });
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <ol className="mb-6 grid grid-cols-2 gap-2 text-xs font-semibold" aria-label="Registration progress">
        <li aria-current="step" className="border-t-2 border-primary pt-2 text-primary">1. Account</li>
        <li className="border-t-2 border-border pt-2 text-muted">2. Your profile</li>
      </ol>
      <h1 className="text-2xl font-extrabold tracking-tight text-ink">Create your account</h1>
      <p className="mt-1 text-base text-muted">Choose how you will use VentureBridge.</p>
      {errors.form && <InlineAlert tone="danger" className="mt-6">{errors.form}</InlineAlert>}
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium text-ink">Account type</legend>
          <div className="grid grid-cols-1 gap-2 min-[360px]:grid-cols-2">
            {(["business", "investor"] as RegRole[]).map((r) => (
              <label
                key={r}
                className={cn(
                  "flex min-h-11 cursor-pointer flex-col rounded-md border-2 px-3.5 py-3 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-primary/30",
                  role === r ? "border-primary bg-primary-subtle" : "border-border hover:border-border-strong",
                )}
              >
                <input type="radio" name="role" value={r} checked={role === r} onChange={() => setRole(r)} className="sr-only" />
                {r === "business" ? <Building2 className="mb-2 size-5 text-violet" strokeWidth={1.75} aria-hidden /> : <Briefcase className="mb-2 size-5 text-violet" strokeWidth={1.75} aria-hidden />}
                <span className="text-base font-semibold text-ink">{r === "business" ? "Business" : "Investor"}</span>
                <span className="text-xs text-muted">{r === "business" ? "Seeking investment" : "Looking for opportunities"}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Input label="Email" type="email" autoComplete="email" inputMode="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} required />
        <div>
          <PasswordField
            label="Password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={errors.password}
            aria-describedby="pw-rules"
            required
          />
          <PasswordChecklist id="pw-rules" password={password} />
        </div>
        <PasswordField label="Confirm password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} required />
        <Button type="submit" size="lg" className="w-full" loading={loading} loadingLabel="Creating account">Create account</Button>
      </form>
      <p className="mt-6 text-base text-muted">
        Already registered? <Link href="/login" className="font-medium text-primary hover:underline">Log in</Link>
      </p>
      <p className="mt-3 text-xs text-muted">
        By creating an account you agree to the <Link href="/terms" className="underline">Terms of Use</Link> and{" "}
        <Link href="/privacy" className="underline">Privacy Policy</Link>.
      </p>
    </>
  );
}
