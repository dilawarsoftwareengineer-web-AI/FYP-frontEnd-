"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle, BarChart3, Bell, Bot, Briefcase, Building2, ChevronsLeft, Columns3, FileText, History, Home,
  LogOut, Menu, MessageSquare, Search, Settings, Shield, SlidersHorizontal, Star, Table2, Target, Users, X,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/providers/auth-provider";
import { NAV, canAccess, isActive } from "@/lib/navigation";
import { notificationApi, toPage } from "@/lib/api/endpoints";
import { cn, getInitials, humanize } from "@/lib/utils";
import { ForbiddenState, LoadingBlock } from "@/components/shared/states";

const ICONS: Record<string, LucideIcon> = {
  home: Home, building: Building2, table: Table2, history: History, shield: Shield, search: Search,
  chart: BarChart3, file: FileText, message: MessageSquare, star: Star, assistant: Bot, settings: Settings,
  target: Target, columns: Columns3, sliders: SlidersHorizontal, briefcase: Briefcase, users: Users, alert: AlertTriangle,
};

function SidebarNav({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  const { user } = useAuth();
  const pathname = usePathname();
  if (!user) return null;
  return (
    <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-2 py-3">
      <ul className="space-y-0.5">
        {NAV[user.role].map((item) => {
          const Icon = ICONS[item.icon] ?? Home;
          const active = isActive(pathname, item.href);
          return (
            <li key={item.href}>
              <Link
                href={item.href}
                onClick={onNavigate}
                aria-current={active ? "page" : undefined}
                title={collapsed ? item.label : undefined}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm text-white/75 hover:bg-navy-hover hover:text-white",
                  active && "bg-navy-hover font-medium text-white",
                  collapsed && "justify-center px-2",
                )}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function Brand({ collapsed }: { collapsed?: boolean }) {
  return (
    <Link href="/" className="flex items-center gap-2 font-semibold text-white">
      <span className="flex h-7 w-7 items-center justify-center rounded-md bg-primary text-sm">VB</span>
      {!collapsed && <span>VentureBridge</span>}
    </Link>
  );
}

function UserMenu() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, []);
  if (!user) return null;
  const name = user.display_name || user.email;
  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-2 rounded-md px-2 py-1 hover:bg-page"
      >
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-navy text-xs font-medium text-white">
          {getInitials(name)}
        </span>
        <span className="hidden text-left sm:block">
          <span className="block max-w-40 truncate text-sm font-medium">{name}</span>
          <span className="block text-xs text-muted">{humanize(user.role)}</span>
        </span>
      </button>
      {open && (
        <div role="menu" className="absolute right-0 z-30 mt-1 w-48 rounded-md border border-border bg-surface py-1 shadow-sm">
          <Link role="menuitem" href="/dashboard/settings" onClick={() => setOpen(false)} className="block px-3 py-2 text-sm hover:bg-page">
            Settings
          </Link>
          <button
            role="menuitem"
            type="button"
            className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-page"
            onClick={async () => {
              setOpen(false);
              await logout();
              router.replace("/login");
            }}
          >
            <LogOut className="h-4 w-4" aria-hidden /> Log out
          </button>
        </div>
      )}
    </div>
  );
}

function NotificationBell() {
  const { user } = useAuth();
  const q = useQuery({
    queryKey: ["notifications", "bell"],
    queryFn: async () => toPage(await notificationApi.list(1, 20)),
    enabled: !!user && user.role !== "admin",
    refetchInterval: 60_000,
  });
  if (!user || user.role === "admin") return null;
  const unread = q.data?.items.filter((n) => !n.read).length ?? 0;
  return (
    <Link
      href="/dashboard/notifications"
      className="relative rounded-md p-2 text-muted hover:bg-page hover:text-ink"
      aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
    >
      <Bell className="h-5 w-5" aria-hidden />
      {unread > 0 && (
        <span className="tabular absolute right-0.5 top-0.5 min-w-4 rounded-full bg-danger px-1 text-center text-[10px] font-semibold leading-4 text-white">
          {unread > 9 ? "9+" : unread}
        </span>
      )}
    </Link>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, status } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [drawer, setDrawer] = useState(false);

  useEffect(() => {
    if (status === "anonymous") router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [status, router, pathname]);

  useEffect(() => {
    if (user?.role === "admin" && pathname === "/dashboard") router.replace("/dashboard/admin");
  }, [user, pathname, router]);

  if (status === "loading" || status === "anonymous") {
    return (
      <div className="mx-auto w-full max-w-md p-8">
        <LoadingBlock rows={2} label="Checking your session" />
      </div>
    );
  }
  if (status === "error" || !user) {
    return (
      <div className="mx-auto w-full max-w-lg p-8 text-center" role="alert">
        <p className="text-sm">We could not verify your session because the server is unreachable.</p>
        <button type="button" className="mt-3 text-sm text-primary underline" onClick={() => location.reload()}>
          Reload
        </button>
      </div>
    );
  }

  const allowed = canAccess(user.role, pathname);

  return (
    <div className="flex min-h-screen bg-page">
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 flex-col bg-navy lg:flex",
          collapsed ? "w-16" : "w-64",
        )}
      >
        <div className={cn("flex h-14 items-center px-4", collapsed && "justify-center px-2")}>
          <Brand collapsed={collapsed} />
        </div>
        <SidebarNav collapsed={collapsed} />
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          className="m-2 flex items-center justify-center gap-2 rounded-md p-2 text-xs text-white/70 hover:bg-navy-hover"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <ChevronsLeft className={cn("h-4 w-4", collapsed && "rotate-180")} aria-hidden />
          {!collapsed && "Collapse"}
        </button>
      </aside>

      {drawer && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-ink/40" onClick={() => setDrawer(false)} />
          <div className="absolute inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col bg-navy">
            <div className="flex h-14 items-center justify-between px-4">
              <Brand />
              <button type="button" onClick={() => setDrawer(false)} aria-label="Close navigation" className="p-1 text-white">
                <X className="h-5 w-5" aria-hidden />
              </button>
            </div>
            <SidebarNav collapsed={false} onNavigate={() => setDrawer(false)} />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-3 border-b border-border bg-surface px-3 sm:px-6">
          <button
            type="button"
            className="rounded-md p-2 hover:bg-page lg:hidden"
            onClick={() => setDrawer(true)}
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <div className="flex-1" />
          <div className="flex items-center gap-1 sm:gap-3">
            <NotificationBell />
            <UserMenu />
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-3 py-5 sm:px-6 sm:py-6">
          {allowed ? children : <ForbiddenState />}
        </main>
      </div>
    </div>
  );
}
