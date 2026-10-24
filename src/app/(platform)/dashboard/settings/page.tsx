"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function SettingsPage() {
  const { user, isAuthenticated, logout } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  const handleSave = () => {
    toast.success("Settings saved successfully");
  };

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  if (!user) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-primary-text mb-2">
          Please log in
        </h2>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-primary-text mb-2">Settings</h1>
        <p className="text-secondary-text">
          Manage your account settings and preferences
        </p>
      </div>

      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Account Information</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <Input label="Name" value={user.name} disabled />
            <Input label="Email" value={user.email} disabled />
            <Input label="Role" value={user.role} disabled />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Change Password</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <Input label="Current Password" type="password" placeholder="••••••••" />
            <Input label="New Password" type="password" placeholder="••••••••" />
            <Input
              label="Confirm New Password"
              type="password"
              placeholder="••••••••"
            />
            <Button onClick={handleSave}>Update Password</Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text">Preferences</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-primary-text">Email Notifications</p>
                <p className="text-sm text-secondary-text">
                  Receive email updates about your account
                </p>
              </div>
              <input type="checkbox" className="rounded border-border" defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-primary-text">Message Notifications</p>
                <p className="text-sm text-secondary-text">
                  Get notified when you receive new messages
                </p>
              </div>
              <input type="checkbox" className="rounded border-border" defaultChecked />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <h3 className="font-semibold text-primary-text text-error">
            Danger Zone
          </h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <p className="font-medium text-primary-text mb-1">Sign Out</p>
              <p className="text-sm text-secondary-text mb-4">
                Sign out of your account on this device
              </p>
              <Button variant="danger" onClick={handleLogout}>
                Sign Out
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
