"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import { UserRole } from "@/types/domain";
import {
  LayoutDashboard,
  Building2,
  Users,
  Shield,
  BarChart3,
  MessageSquare,
  Star,
  Settings,
  Search,
  FileText,
  Bot,
  Bell,
  LogOut,
} from "lucide-react";

interface NavItem {
  label: string;
  href: string;
  icon: React.ElementType;
  roles: UserRole[];
}

const navItems: NavItem[] = [
  {
    label: "Overview",
    href: "/dashboard",
    icon: LayoutDashboard,
    roles: ["business", "investor", "admin"],
  },
  {
    label: "Business Profile",
    href: "/dashboard/business-profile",
    icon: Building2,
    roles: ["business"],
  },
  {
    label: "Investor Profile",
    href: "/dashboard/investor-profile",
    icon: Users,
    roles: ["investor"],
  },
  {
    label: "Verification",
    href: "/dashboard/verification",
    icon: Shield,
    roles: ["business"],
  },
  {
    label: "Recommendations",
    href: "/dashboard/recommendations",
    icon: Search,
    roles: ["investor"],
  },
  {
    label: "Discover",
    href: "/dashboard/discover",
    icon: Search,
    roles: ["investor"],
  },
  {
    label: "Analytics",
    href: "/dashboard/analytics",
    icon: BarChart3,
    roles: ["business"],
  },
  {
    label: "Fundability Report",
    href: "/dashboard/reports/fundability",
    icon: FileText,
    roles: ["business"],
  },
  {
    label: "Messages",
    href: "/dashboard/messages",
    icon: MessageSquare,
    roles: ["business", "investor"],
  },
  {
    label: "Reviews",
    href: "/dashboard/reviews",
    icon: Star,
    roles: ["business", "investor"],
  },
  {
    label: "AI Assistant",
    href: "/dashboard/assistant",
    icon: Bot,
    roles: ["business", "investor"],
  },
  {
    label: "Notifications",
    href: "/dashboard/notifications",
    icon: Bell,
    roles: ["business", "investor"],
  },
  {
    label: "Settings",
    href: "/dashboard/settings",
    icon: Settings,
    roles: ["business", "investor"],
  },
  // Admin items
  {
    label: "Users",
    href: "/admin/users",
    icon: Users,
    roles: ["admin"],
  },
  {
    label: "Verifications",
    href: "/admin/verifications",
    icon: Shield,
    roles: ["admin"],
  },
  {
    label: "Reviews",
    href: "/admin/reviews",
    icon: Star,
    roles: ["admin"],
  },
  {
    label: "Fraud Alerts",
    href: "/admin/fraud-alerts",
    icon: BarChart3,
    roles: ["admin"],
  },
  {
    label: "Analytics",
    href: "/admin/analytics",
    icon: BarChart3,
    roles: ["admin"],
  },
  {
    label: "Audit Logs",
    href: "/admin/audit-logs",
    icon: FileText,
    roles: ["admin"],
  },
];

function SidebarContent() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  if (!user) return null;

  const role = user.role as UserRole;
  const filteredItems = navItems.filter((item) => item.roles.includes(role));

  return (
    <aside className="w-64 bg-surface border-r border-border flex flex-col h-screen sticky top-0">
      <div className="p-6 border-b border-border">
        <Link href="/" className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary-emerald flex items-center justify-center">
            <span className="text-white font-bold text-lg">V</span>
          </div>
          <span className="text-xl font-semibold text-primary-text">
            Venture Bridge
          </span>
        </Link>
      </div>

      <nav className="flex-1 p-4 space-y-1 overflow-auto">
        {filteredItems.map((item) => {
          const Icon = item.icon;
          const isActive = pathname === item.href;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                isActive
                  ? "bg-light-emerald text-primary-emerald"
                  : "text-secondary-text hover:bg-primary-background hover:text-primary-text"
              )}
            >
              <Icon className="w-5 h-5" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-border">
        <button
          onClick={logout}
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-secondary-text hover:bg-primary-background hover:text-primary-text transition-colors w-full"
        >
          <LogOut className="w-5 h-5" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}

export function AppSidebar() {
  return (
    <Suspense fallback={<div className="w-64 bg-surface border-r border-border" />}>
      <SidebarContent />
    </Suspense>
  );
}
