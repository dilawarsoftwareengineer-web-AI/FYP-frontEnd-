"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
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
      <h1 className="text-xl font-semibold">Create account</h1>
      <p className="mt-1 text-sm text-muted">Choose how you will use VentureBridge.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">Account type</legend>
          <div className="grid grid-cols-2 gap-2" role="radiogroup">
            {(["business", "investor"] as RegRole[]).map((r) => (
              <label
                key={r}
                className={cn(
                  "flex cursor-pointer flex-col rounded-md border px-3 py-2 text-sm",
                  role === r ? "border-primary bg-primary/5" : "border-border",
                )}
              >
                <input type="radio" name="role" value={r} checked={role === r} onChange={() => setRole(r)} className="sr-only" />
                <span className="font-medium">{r === "business" ? "Business" : "Investor"}</span>
                <span className="text-xs text-muted">{r === "business" ? "Seeking investment" : "Looking for opportunities"}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Input label="Email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={errors.email} required />
        <Input
          label="Password"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
          hint="At least 8 characters with uppercase, lowercase, a number and a symbol."
          required
        />
        <Input label="Confirm password" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} required />
        {errors.form && <p role="alert" className="rounded-md bg-danger/10 px-3 py-2 text-sm text-danger">{errors.form}</p>}
        <Button type="submit" className="w-full" loading={loading}>Create account</Button>
      </form>
      <p className="mt-4 text-center text-sm text-muted">
        Already registered? <Link href="/login" className="text-primary hover:underline">Log in</Link>
      </p>
      <p className="mt-2 text-center text-xs text-muted">
        By creating an account you agree to the <Link href="/terms" className="underline">Terms of Use</Link> and{" "}
        <Link href="/privacy" className="underline">Privacy Policy</Link>.
      </p>
    </>
  );
}
