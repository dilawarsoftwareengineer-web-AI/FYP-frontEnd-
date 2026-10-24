"use client";

import { useState } from "react";
import Link from "next/link";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { toast } from "sonner";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [isSubmitted, setIsSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitted(true);
    toast.success("Password reset link sent to your email");
  };

  if (isSubmitted) {
    return (
      <Card>
        <CardContent className="p-8 text-center">
          <div className="w-16 h-16 rounded-full bg-light-emerald flex items-center justify-center mx-auto mb-4">
            <svg
              className="w-8 h-8 text-primary-emerald"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
          </div>
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Check your email
          </h1>
          <p className="text-sm text-secondary-text mb-6">
            We've sent a password reset link to {email}
          </p>
          <Link href="/login">
            <Button variant="primary" className="w-full">
              Back to login
            </Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="p-8">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Reset your password
          </h1>
          <p className="text-sm text-secondary-text">
            Enter your email and we'll send you a reset link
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
          <Button type="submit" variant="primary" className="w-full">
            Send reset link
          </Button>
        </form>

        <p className="text-center text-sm text-secondary-text">
          Remember your password?{" "}
          <Link href="/login" className="text-primary-emerald hover:underline">
            Sign in
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
