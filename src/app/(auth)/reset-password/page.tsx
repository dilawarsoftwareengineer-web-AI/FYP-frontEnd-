"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { InlineAlert, LoadingBlock } from "@/components/shared/states";
import { PasswordChecklist, PasswordField } from "../_components/password-field";
import { authApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { passwordIssues } from "@/lib/utils";

export default function ResetPasswordPage() {
  const [token, setToken] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- read token from URL once on mount
    setToken(new URLSearchParams(window.location.search).get("token") ?? "");
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    const issues = passwordIssues(password);
    if (issues.length) errs.password = `Password needs ${issues.join(", ")}.`;
    if (password !== confirm) errs.confirm = "Passwords do not match.";
    setErrors(errs);
    if (Object.keys(errs).length || !token) return;
    setLoading(true);
    try {
      await authApi.resetPassword(token, password);
      setDone(true);
    } catch (err) {
      setErrors({
        form: err instanceof ApiError && err.status === 400 ? "This reset link has expired or was already used. Request a new one." : errorMessage(err),
      });
    } finally {
      setLoading(false);
    }
  }

  if (token === null) return <LoadingBlock rows={3} label="Checking reset link" />;
  if (!token) {
    return (
      <>
        <h1 className="text-2xl font-extrabold tracking-tight text-ink">Invalid reset link</h1>
        <InlineAlert tone="danger" className="mt-6">The link is missing its token. Request a new one.</InlineAlert>
        <Link href="/forgot-password" className={buttonClasses("primary", "lg", "mt-6 w-full")}>Request a new link</Link>
      </>
    );
  }
  if (done) {
    return (
      <>
        <h1 className="text-2xl font-extrabold tracking-tight text-ink">Password updated</h1>
        <InlineAlert tone="success" role="status" className="mt-6">You can now log in with your new password.</InlineAlert>
        <Link href="/login" className={buttonClasses("primary", "lg", "mt-6 w-full")}>Log in</Link>
      </>
    );
  }
  return (
    <>
      <h1 className="text-2xl font-extrabold tracking-tight text-ink">Choose a new password</h1>
      <p className="mt-1 text-base text-muted">Your new password must meet all the rules below.</p>
      {errors.form && (
        <InlineAlert tone="danger" className="mt-6" action={<Link href="/forgot-password" className="text-sm font-medium text-primary hover:underline">New link</Link>}>
          {errors.form}
        </InlineAlert>
      )}
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <div>
          <PasswordField label="New password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} error={errors.password} aria-describedby="pw-rules" required />
          <PasswordChecklist id="pw-rules" password={password} />
        </div>
        <PasswordField label="Confirm password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} required />
        <Button type="submit" size="lg" className="w-full" loading={loading} loadingLabel="Updating">Update password</Button>
      </form>
    </>
  );
}
