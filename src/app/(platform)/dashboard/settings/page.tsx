"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { authApi } from "@/lib/api/endpoints";
import { ApiError, errorMessage } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { passwordIssues, humanize, cn, NOT_AVAILABLE } from "@/lib/utils";
import { PageHeader } from "@/components/shared/misc";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { NotificationPreferencesCard } from "@/components/settings/notification-preferences";

const SECTIONS = [
  { id: "account", label: "Account" },
  { id: "security", label: "Security" },
  { id: "notifications", label: "Notifications" },
  { id: "session", label: "Session" },
] as const;
type SectionId = (typeof SECTIONS)[number]["id"];

const RULES = ["at least 8 characters", "an uppercase letter", "a lowercase letter", "a number", "a symbol"];

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [section, setSection] = useState<SectionId>("account");
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [confirmLogout, setConfirmLogout] = useState(false);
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
      setCurrent("");
      setNext("");
      setConfirm("");
      toast.success("Password changed.");
    } catch (err) {
      if (err instanceof ApiError && (err.status === 400 || err.status === 401)) setErrors({ current: "Current password is incorrect." });
      else toast.error(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  const go = (id: SectionId) => {
    setSection(id);
    document.getElementById(`settings-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  const issues = next ? passwordIssues(next) : null;

  return (
    <>
      <PageHeader title="Settings" description="Manage your account details, password, notifications and session." />
      <div className="grid gap-6 lg:grid-cols-[200px_minmax(0,1fr)]">
        <nav aria-label="Settings sections" className="lg:sticky lg:top-20 lg:self-start">
          <ul className="flex gap-1 overflow-x-auto border-b border-border lg:flex-col lg:border-b-0">
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <button
                  type="button"
                  onClick={() => go(s.id)}
                  aria-current={section === s.id ? "true" : undefined}
                  className={cn(
                    "relative h-10 whitespace-nowrap px-3 text-sm font-medium lg:w-full lg:rounded-md lg:text-left",
                    section === s.id
                      ? "text-ink after:absolute after:inset-x-0 after:bottom-0 after:h-0.5 after:bg-primary lg:bg-hover lg:after:hidden"
                      : "text-muted hover:text-ink lg:hover:bg-hover",
                  )}
                >
                  {s.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>
        <div className="max-w-2xl space-y-6">
          <Card id="settings-account" aria-labelledby="settings-account-title" className="scroll-mt-20">
            <CardHeader title="Account" titleId="settings-account-title" description="Contact support to change the email linked to your account." />
            <CardContent>
              <dl className="grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-muted">Email</dt>
                  <dd className="mt-0.5 break-all font-medium text-ink">{user?.email ?? NOT_AVAILABLE}</dd>
                </div>
                <div>
                  <dt className="text-muted">Role</dt>
                  <dd className="mt-0.5 font-medium text-ink">{humanize(user?.role)}</dd>
                </div>
              </dl>
            </CardContent>
          </Card>

          <form id="settings-security" onSubmit={changePassword} noValidate className="scroll-mt-20">
            <Card aria-labelledby="settings-security-title">
              <CardHeader title="Change password" titleId="settings-security-title" description={`Use ${RULES.join(", ")}.`} />
              <CardContent>
                <fieldset disabled={saving} className="space-y-4">
                  <Input label="Current password" type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} error={errors.current} />
                  <Input
                    label="New password"
                    type="password"
                    autoComplete="new-password"
                    value={next}
                    onChange={(e) => setNext(e.target.value)}
                    error={errors.next}
                    hint={issues === null ? undefined : issues.length === 0 ? "Password meets all requirements." : `Still needs ${issues.join(", ")}.`}
                  />
                  <Input label="Confirm new password" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} error={errors.confirm} />
                </fieldset>
              </CardContent>
              <CardFooter className="flex justify-end">
                <Button type="submit" loading={saving} loadingLabel="Saving">Change password</Button>
              </CardFooter>
            </Card>
          </form>

          <NotificationPreferencesCard id="settings-notifications" />

          <Card id="settings-session" aria-labelledby="settings-session-title" className="scroll-mt-20 border-danger-border">
            <CardHeader title="Session" titleId="settings-session-title" description="Log out of VentureBridge on this device. Unsaved changes on other tabs will be lost." />
            <CardContent>
              <Button variant="danger" onClick={() => setConfirmLogout(true)}>Log out</Button>
            </CardContent>
          </Card>
        </div>
      </div>
      <Dialog
        open={confirmLogout}
        onClose={() => !loggingOut && setConfirmLogout(false)}
        title="Log out of VentureBridge?"
        footer={
          <>
            <Button variant="secondary" data-autofocus onClick={() => setConfirmLogout(false)} disabled={loggingOut}>Cancel</Button>
            <Button
              variant="destructive"
              loading={loggingOut}
              loadingLabel="Logging out"
              onClick={async () => {
                setLoggingOut(true);
                await logout();
                router.replace("/login");
              }}
            >
              Log out
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-2">You will need to sign in again to access your dashboard.</p>
      </Dialog>
    </>
  );
}
