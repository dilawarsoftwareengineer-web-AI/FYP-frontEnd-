"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { InlineAlert } from "@/components/shared/states";
import { PasswordField } from "../_components/password-field";
import { ApiError } from "@/lib/api/client";
import { homeForRole, useAuth } from "@/providers/auth-provider";

function safeNext(): string | null {
  if (typeof window === "undefined") return null;
  const n = new URLSearchParams(window.location.search).get("next");
  return n && n.startsWith("/dashboard") ? n : null;
}

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    // Uncontrolled inputs, read on submit: on slow devices text typed before hydration was
    // wiped when React took over controlled inputs, so valid logins failed with "Enter your email".
    const form = e.currentTarget;
    const email = form.querySelector<HTMLInputElement>('input[type="email"]')?.value ?? "";
    const password = form.querySelector<HTMLInputElement>('input[autocomplete="current-password"]')?.value ?? "";
    if (!email || !password) {
      setError("Enter your email and password.");
      return;
    }
    setLoading(true);
    try {
      const user = await login(email.trim(), password);
      router.replace(safeNext() ?? homeForRole(user.role));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setError("Incorrect email or password.");
      else if (err instanceof ApiError && err.status === 429) setError("Too many attempts. Please wait 15 minutes and try again.");
      else setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <h1 className="text-xl font-semibold tracking-tight text-ink">Log in to your account</h1>
      <p className="mt-1 text-base text-muted">Access your VentureBridge dashboard.</p>
      {error && (
        <InlineAlert tone="danger" className="mt-6">
          {error}
        </InlineAlert>
      )}
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <Input label="Email" type="email" autoComplete="email" inputMode="email" required />
        <PasswordField
          label="Password"
          autoComplete="current-password"
          required
        />
        <div className="flex justify-end">
          <Link href="/forgot-password" className="text-sm font-medium text-primary hover:underline">Forgot password?</Link>
        </div>
        <Button type="submit" size="lg" className="w-full" loading={loading} loadingLabel="Logging in">
          Log in
        </Button>
      </form>
      <p className="mt-6 text-base text-muted">
        New to VentureBridge?{" "}
        <Link href="/register" className="font-medium text-primary hover:underline">Create account</Link>
      </p>
    </>
  );
}
