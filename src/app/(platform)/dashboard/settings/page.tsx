"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { authApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { passwordIssues, humanize } from "@/lib/utils";
import { PageHeader } from "@/components/shared/misc";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  async function changePassword(e: React.FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!current) errs.current = "Enter your current password.";
    const issues = passwordIssues(next);
    if (issues.length) errs.next = `Password needs ${issues.join(", ")}.`;
    if (next !== confirm) errs.confirm = "Passwords do not match.";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setSaving(true);
    try {
      await authApi.changePassword(current, next);
      setCurrent(""); setNext(""); setConfirm("");
      toast.success("Password changed.");
    } catch (err) {
      if (err instanceof ApiError && (err.status === 400 || err.status === 401)) setErrors({ current: "Current password is incorrect." });
      else toast.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <PageHeader title="Settings" />
      <div className="max-w-2xl space-y-6">
        <Card>
          <CardHeader title="Account" />
          <CardContent>
            <dl className="grid gap-3 text-sm sm:grid-cols-2">
              <div><dt className="text-muted">Email</dt><dd className="font-medium">{user?.email}</dd></div>
              <div><dt className="text-muted">Role</dt><dd className="font-medium">{humanize(user?.role)}</dd></div>
            </dl>
          </CardContent>
        </Card>
        <form onSubmit={changePassword} noValidate>
          <Card>
            <CardHeader title="Change password" />
            <CardContent className="space-y-4">
              <Input label="Current password" type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} error={errors.current} />
              <Input label="New password" type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} error={errors.next} />
              <Input label="Confirm new password" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} />
            </CardContent>
            <CardFooter className="flex justify-end">
              <Button type="submit" loading={saving}>Change password</Button>
            </CardFooter>
          </Card>
        </form>
        <Card>
          <CardHeader title="Session" description="Log out of VentureBridge on this device." />
          <CardContent>
            <Button
              variant="danger"
              loading={loggingOut}
              onClick={async () => {
                setLoggingOut(true);
                await logout();
                router.replace("/login");
              }}
            >
              Log out
            </Button>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
