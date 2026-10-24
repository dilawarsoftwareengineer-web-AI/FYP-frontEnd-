"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/providers/auth-provider";
import { UserRole } from "@/types/domain";

export default function LoginPage() {
  const router = useRouter();
  const { login, loginAsRole } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    const success = await login(email, password);
    setIsLoading(false);
    if (success) {
      // Wait for state to update
      setTimeout(() => {
        router.push("/dashboard");
      }, 100);
    }
  };

  const handleRoleLogin = (role: UserRole) => {
    console.log("handleRoleLogin called with:", role);
    loginAsRole(role);
    // Force a full page reload to ensure auth state is properly loaded
    setTimeout(() => {
      console.log("Redirecting to dashboard...");
      window.location.href = "/dashboard";
    }, 300);
  };

  return (
    <Card>
      <CardContent className="p-8">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-primary-text mb-2">Welcome back</h1>
          <p className="text-sm text-secondary-text">
            Sign in to your Venture Bridge account
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 mb-6">
          <Input
            label="Email"
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <Input
            label="Password"
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <div className="flex items-center justify-between text-sm">
            <label className="flex items-center gap-2 text-secondary-text">
              <input type="checkbox" className="rounded border-border" />
              Remember me
            </label>
            <Link
              href="/forgot-password"
              className="text-primary-emerald hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <Button type="submit" variant="primary" className="w-full" disabled={isLoading}>
            {isLoading ? "Signing in..." : "Sign in"}
          </Button>
        </form>

        <div className="relative mb-6">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-border" />
          </div>
          <div className="relative flex justify-center text-sm">
            <span className="px-2 bg-surface text-secondary-text">
              Quick Access
            </span>
          </div>
        </div>

        <div className="space-y-2 mb-6">
          <Button
            variant="secondary"
            className="w-full"
            onClick={() => handleRoleLogin("business")}
          >
            Login as Business
          </Button>
          <Button
            variant="secondary"
            className="w-full"
            onClick={() => handleRoleLogin("investor")}
          >
            Login as Investor
          </Button>
          <Button
            variant="secondary"
            className="w-full"
            onClick={() => handleRoleLogin("admin")}
          >
            Login as Admin
          </Button>
        </div>

        <p className="text-center text-sm text-secondary-text">
          Don't have an account?{" "}
          <Link href="/register" className="text-primary-emerald hover:underline">
            Sign up
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
