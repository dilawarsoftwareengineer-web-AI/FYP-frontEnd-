"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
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

  if (token === null) return <p className="text-sm text-muted">Loading...</p>;
  if (!token) {
    return (
      <div role="alert">
        <h1 className="text-xl font-semibold">Invalid reset link</h1>
        <p className="mt-2 text-sm text-muted">The link is missing its token.</p>
        <Link href="/forgot-password" className="mt-4 inline-block text-sm text-primary hover:underline">Request a new link</Link>
      </div>
    );
  }
  if (done) {
    return (
      <div role="status">
        <h1 className="text-xl font-semibold">Password updated</h1>
        <p className="mt-2 text-sm text-muted">You can now log in with your new password.</p>
        <Link href="/login" className="mt-4 inline-block text-sm text-primary hover:underline">Log in</Link>
      </div>
    );
  }
  return (
    <>
      <h1 className="text-xl font-semibold">Choose a new password</h1>
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <Input label="New password" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} error={errors.password} required />
        <Input label="Confirm password" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} required />
        {errors.form && <p role="alert" className="rounded-md bg-danger/10 px-3 py-2 text-sm text-danger">{errors.form}</p>}
        <Button type="submit" className="w-full" loading={loading}>Update password</Button>
      </form>
    </>
  );
}
