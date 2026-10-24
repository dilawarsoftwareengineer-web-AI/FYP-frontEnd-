"use client";

import { Bell, Search, User } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/providers/auth-provider";
import { getInitials } from "@/lib/utils";

export function AppHeader() {
  const { user } = useAuth();

  return (
    <header className="h-16 bg-surface border-b border-border flex items-center justify-between px-6">
      <div className="flex items-center gap-4 flex-1">
        <div className="relative max-w-md w-full">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-text" />
          <input
            type="text"
            placeholder="Search..."
            className="w-full h-9 pl-10 pr-4 rounded-lg border border-border bg-primary-background text-sm focus:outline-none focus:ring-2 focus:ring-primary-emerald focus:border-transparent"
          />
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Button variant="ghost" size="sm">
          <Bell className="w-5 h-5" />
        </Button>
        <div className="flex items-center gap-3 pl-3 border-l border-border">
          <div className="w-8 h-8 rounded-full bg-primary-emerald flex items-center justify-center text-white text-sm font-medium">
            {user?.name ? getInitials(user.name) : "U"}
          </div>
          <div className="hidden sm:block">
            <p className="text-sm font-medium text-primary-text">{user?.name}</p>
            <p className="text-xs text-secondary-text capitalize">{user?.role}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
