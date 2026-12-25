"use client";

import Link from "next/link";
import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Button, buttonClasses } from "@/components/ui/button";
import { InlineAlert } from "@/components/shared/states";
import { authApi } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setError("Enter a valid email address.");
    setLoading(true);
    try {
      await authApi.forgotPassword(email.trim());
      setSent(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  if (sent) {
    return (
      <>
        <h1 className="text-2xl font-extrabold tracking-tight text-ink">Check your email</h1>
        <InlineAlert tone="success" role="status" className="mt-6">
          If an account exists for {email}, a password reset link has been sent. The link expires after a short time and can be used once.
        </InlineAlert>
        <Link href="/login" className={buttonClasses("secondary", "lg", "mt-6 w-full")}>Back to log in</Link>
      </>
    );
  }
  return (
    <>
      <h1 className="text-2xl font-extrabold tracking-tight text-ink">Reset your password</h1>
      <p className="mt-1 text-base text-muted">Enter your account email and we will send a reset link.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <Input label="Email" type="email" autoComplete="email" inputMode="email" value={email} onChange={(e) => setEmail(e.target.value)} error={error ?? undefined} required />
        <Button type="submit" size="lg" className="w-full" loading={loading} loadingLabel="Sending">Send reset link</Button>
      </form>
      <p className="mt-6 text-base text-muted">
        Remembered it? <Link href="/login" className="font-medium text-primary hover:underline">Back to log in</Link>
      </p>
    </>
  );
}
