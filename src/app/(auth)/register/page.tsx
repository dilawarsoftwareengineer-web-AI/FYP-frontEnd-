"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Building2, User, Shield } from "lucide-react";
import { UserRole } from "@/types/domain";

export default function RegisterPage() {
  const router = useRouter();
  const [selectedRole, setSelectedRole] = useState<UserRole | null>(null);

  const handleRoleSelect = (role: UserRole) => {
    setSelectedRole(role);
    // Navigate to onboarding flow
    setTimeout(() => {
      router.push("/login");
    }, 500);
  };

  return (
    <Card>
      <CardContent className="p-8">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-primary-text mb-2">
            Create your account
          </h1>
          <p className="text-sm text-secondary-text">
            Choose your role to get started
          </p>
        </div>

        <div className="space-y-4">
          <button
            onClick={() => handleRoleSelect("business")}
            className={`w-full p-6 rounded-lg border-2 text-left transition-all ${
              selectedRole === "business"
                ? "border-primary-emerald bg-light-emerald"
                : "border-border hover:border-primary-emerald bg-surface"
            }`}
          >
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-lg bg-primary-emerald/10 flex items-center justify-center flex-shrink-0">
                <Building2 className="w-6 h-6 text-primary-emerald" />
              </div>
              <div>
                <h3 className="font-semibold text-primary-text mb-1">
                  I'm a Business
                </h3>
                <p className="text-sm text-secondary-text">
                  Create a business profile, upload documents for verification,
                  and connect with investors.
                </p>
              </div>
            </div>
          </button>

          <button
            onClick={() => handleRoleSelect("investor")}
            className={`w-full p-6 rounded-lg border-2 text-left transition-all ${
              selectedRole === "investor"
                ? "border-primary-emerald bg-light-emerald"
                : "border-border hover:border-primary-emerald bg-surface"
            }`}
          >
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-lg bg-primary-emerald/10 flex items-center justify-center flex-shrink-0">
                <User className="w-6 h-6 text-primary-emerald" />
              </div>
              <div>
                <h3 className="font-semibold text-primary-text mb-1">
                  I'm an Investor
                </h3>
                <p className="text-sm text-secondary-text">
                  Define investment preferences, discover verified businesses,
                  and make informed investment decisions.
                </p>
              </div>
            </div>
          </button>
        </div>

        <p className="text-center text-sm text-secondary-text mt-6">
          Already have an account?{" "}
          <Link href="/login" className="text-primary-emerald hover:underline">
            Sign in
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
