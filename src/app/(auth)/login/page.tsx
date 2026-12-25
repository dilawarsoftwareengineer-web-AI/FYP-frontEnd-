"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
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

// Only the address is kept, never the password; the session itself is an HttpOnly cookie set by the server.
const REMEMBER_KEY = "vb.login.email";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const emailRef = useRef<HTMLInputElement>(null);
  const rememberRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem(REMEMBER_KEY);
    if (!saved) return;
    if (emailRef.current && !emailRef.current.value) emailRef.current.value = saved;
    if (rememberRef.current) rememberRef.current.checked = true;
  }, []);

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
      if (rememberRef.current?.checked) window.localStorage.setItem(REMEMBER_KEY, email.trim());
      else window.localStorage.removeItem(REMEMBER_KEY);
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
      <h1 className="text-2xl font-extrabold tracking-tight text-ink">Log in to your account</h1>
      <p className="mt-1 text-base text-muted">Access your VentureBridge dashboard.</p>
      {error && (
        <InlineAlert tone="danger" className="mt-6">
          {error}
        </InlineAlert>
      )}
      <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
        <Input ref={emailRef} label="Email" type="email" autoComplete="email" inputMode="email" required />
        <PasswordField
          label="Password"
          autoComplete="current-password"
          required
        />
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="flex items-center gap-2 text-sm text-ink-2" title="Saves your email address in this browser. Your password is never saved.">
            <input ref={rememberRef} type="checkbox" className="size-4 rounded-sm accent-primary" />
            Remember me on this device
          </label>
          <Link href="/forgot-password" className="text-sm font-semibold text-primary hover:underline">Forgot password?</Link>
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
