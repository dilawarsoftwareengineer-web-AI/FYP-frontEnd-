"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle, BarChart3, Bell, Bot, Briefcase, Building2, ChevronsLeft, Columns3, Cpu, FileText, Flag, History, Home,
  LogOut, Menu, MessageSquare, Search, Settings, Shield, SlidersHorizontal, Star, Table2, Target, User, Users, X,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/providers/auth-provider";
import { NAV, canAccess, isActive, type NavItem } from "@/lib/navigation";
import { notificationApi, toPage } from "@/lib/api/endpoints";
import type { Role } from "@/lib/api/types";
import { cn, formatRelativeTime, getInitials, humanize } from "@/lib/utils";
import { ForbiddenState, LoadingBlock } from "@/components/shared/states";
import { Breadcrumbs, type Crumb } from "@/components/layout/breadcrumbs";
import { Button } from "@/components/ui/button";
import { LogoMark } from "@/components/layout/logo";

const ICONS: Record<string, LucideIcon> = {
  home: Home, building: Building2, table: Table2, history: History, shield: Shield, search: Search,
  chart: BarChart3, file: FileText, message: MessageSquare, star: Star, assistant: Bot, settings: Settings,
  target: Target, columns: Columns3, sliders: SlidersHorizontal, briefcase: Briefcase, users: Users, alert: AlertTriangle,
  flag: Flag, cpu: Cpu,
};

const COLLAPSE_KEY = "vb.sidebar.collapsed";

/* ------------------------------------------------------------------ Sidebar (3.13) */

function NavLink({ item, collapsed, drawer, onNavigate }: { item: NavItem; collapsed: boolean; drawer?: boolean; onNavigate?: () => void }) {
  const pathname = usePathname();
  const Icon = ICONS[item.icon] ?? Home;
  const active = isActive(pathname, item.href);
  return (
    <li className="group/nav relative">
      <Link
        href={item.href}
        onClick={onNavigate}
        aria-current={active ? "page" : undefined}
        aria-label={collapsed ? item.label : undefined}
        className={cn(
          "relative flex items-center gap-3 rounded-full px-3 text-base text-navy-text transition-colors duration-(--duration-fast)",
          drawer ? "h-11" : "h-9",
          "hover:bg-navy-hover hover:text-white focus-visible:outline-white",
          active && "bg-linear-to-r from-violet/70 to-violet/25 font-semibold text-white",
          collapsed && "justify-center px-0",
        )}
      >
        {active && <span className="absolute inset-y-1.5 left-0 w-[3px] rounded-full bg-lavender" aria-hidden />}
        <Icon className="size-4 shrink-0" strokeWidth={1.75} aria-hidden />
        {!collapsed && <span className="truncate">{item.label}</span>}
      </Link>
      {collapsed && (
        <span
          role="tooltip"
          className="pointer-events-none absolute left-full top-1/2 z-50 ml-2 hidden -translate-y-1/2 whitespace-nowrap rounded-md bg-ink px-2 py-1 text-xs text-white shadow-md group-focus-within/nav:block group-hover/nav:block"
        >
          {item.label}
        </span>
      )}
    </li>
  );
}

function SidebarNav({ collapsed, drawer, onNavigate }: { collapsed: boolean; drawer?: boolean; onNavigate?: () => void }) {
  const { user } = useAuth();
  if (!user) return null;
  const items = NAV[user.role];
  const main = items.filter((i) => i.group !== "bottom");
  const bottom = items.filter((i) => i.group === "bottom");
  const sections: { label?: string; items: NavItem[] }[] = [];
  for (const it of main) {
    const last = sections[sections.length - 1];
    if (last && last.label === it.group) last.items.push(it);
    else sections.push({ label: it.group, items: [it] });
  }
  return (
    <nav aria-label="Main navigation" className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto overflow-x-visible px-2 pb-3">
        {sections.map((s, i) => (
          <div key={s.label ?? `top-${i}`}>
            {s.label &&
              (collapsed ? (
                <div className="mx-3 my-3 h-px bg-navy-border" aria-hidden />
              ) : (
                <p className="mb-1 mt-6 px-3 text-xs font-medium uppercase tracking-wide text-navy-label">{s.label}</p>
              ))}
            <ul className="space-y-0.5">
              {s.items.map((item) => (
                <NavLink key={item.href} item={item} collapsed={collapsed} drawer={drawer} onNavigate={onNavigate} />
              ))}
            </ul>
          </div>
        ))}
      </div>
      {bottom.length > 0 && (
        <ul className="space-y-0.5 border-t border-navy-border px-2 py-2">
          {bottom.map((item) => (
            <NavLink key={item.href} item={item} collapsed={collapsed} drawer={drawer} onNavigate={onNavigate} />
          ))}
        </ul>
      )}
    </nav>
  );
}

function Wordmark({ collapsed }: { collapsed?: boolean }) {
  return (
    <Link href="/" className="flex items-center gap-2.5 rounded-sm font-display text-md font-bold tracking-tight text-white focus-visible:outline-white" aria-label="VentureBridge home">
      <LogoMark className="bg-white/12 ring-1 ring-white/20" />
      {!collapsed && "VentureBridge"}
    </Link>
  );
}

/* ------------------------------------------------------------------ Top bar (3.14) */

function useDismiss(open: boolean, setOpen: (o: boolean) => void) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        (ref.current?.querySelector("[aria-haspopup]") as HTMLElement | null)?.focus();
      }
    };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open, setOpen]);
  return ref;
}

function UserMenu() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const ref = useDismiss(open, setOpen);
  const menuRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (open) menuRef.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus();
  }, [open]);
  if (!user) return null;
  const name = user.display_name || user.email;
  const profileHref = user.role === "business" ? "/dashboard/business-profile" : user.role === "investor" ? "/dashboard/investor-profile" : "/dashboard/settings";
  const onMenuKey = (e: React.KeyboardEvent) => {
    const items = Array.from(menuRef.current?.querySelectorAll<HTMLElement>("[role=menuitem]") ?? []);
    const i = items.indexOf(document.activeElement as HTMLElement);
    if (e.key === "ArrowDown") { e.preventDefault(); items[(i + 1) % items.length]?.focus(); }
    if (e.key === "ArrowUp") { e.preventDefault(); items[(i - 1 + items.length) % items.length]?.focus(); }
    if (e.key === "Tab") setOpen(false);
  };
  const item = "flex w-full items-center gap-2 px-3 h-9 text-left text-base text-ink-2 hover:bg-hover hover:text-ink focus:bg-hover focus:outline-none [&_svg]:size-4";
  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Account menu for ${name}`}
        onClick={() => setOpen((o) => !o)}
        onKeyDown={(e) => e.key === "ArrowDown" && (e.preventDefault(), setOpen(true))}
        className="flex items-center gap-2 rounded-md p-1 hover:bg-hover sm:pr-2"
      >
        <span className="flex size-8 items-center justify-center rounded-full bg-linear-to-br from-violet to-navy text-xs font-semibold text-white">{getInitials(name)}</span>
        <span className="hidden text-left sm:block">
          <span className="block max-w-40 truncate text-sm font-medium text-ink">{name}</span>
          <span className="block text-xs text-muted">{humanize(user.role)}</span>
        </span>
      </button>
      {open && (
        <div ref={menuRef} role="menu" aria-label="Account" onKeyDown={onMenuKey} className="absolute right-0 z-30 mt-1 w-52 rounded-lg border border-border bg-surface py-1 shadow-md">
          <Link role="menuitem" href={profileHref} onClick={() => setOpen(false)} className={item}>
            <User strokeWidth={1.75} aria-hidden /> Profile
          </Link>
          <Link role="menuitem" href="/dashboard/settings" onClick={() => setOpen(false)} className={item}>
            <Settings strokeWidth={1.75} aria-hidden /> Settings
          </Link>
          <Link role="menuitem" href="/faq" onClick={() => setOpen(false)} className={item}>
            <FileText strokeWidth={1.75} aria-hidden /> Help
          </Link>
          <div className="my-1 h-px bg-border" role="separator" />
          <button
            role="menuitem"
            type="button"
            className={item}
            onClick={async () => {
              setOpen(false);
              await logout();
              router.replace("/login");
            }}
          >
            <LogOut strokeWidth={1.75} aria-hidden /> Log out
          </button>
        </div>
      )}
    </div>
  );
}

function NotificationBell() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const ref = useDismiss(open, setOpen);
  const enabled = !!user && user.role !== "admin";
  const q = useQuery({
    queryKey: ["notifications", "bell"],
    queryFn: async () => toPage(await notificationApi.list(1, 20)),
    enabled,
    refetchInterval: 60_000,
  });
  const markAll = useMutation({
    mutationFn: () => notificationApi.markAllRead(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const markOne = useMutation({
    mutationFn: (id: number) => notificationApi.markRead(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  if (!enabled) return null;
  const items = q.data?.items ?? [];
  const unread = items.filter((n) => !n.read).length;
  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="relative inline-flex size-9 items-center justify-center rounded-md text-ink-2 hover:bg-hover hover:text-ink"
        aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
      >
        <Bell className="size-4" strokeWidth={1.75} aria-hidden />
        {unread > 0 && (
          <span className="tabular absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-danger px-1 text-[10px] font-semibold text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>
      {open && (
        <div role="dialog" aria-label="Notifications" className="fixed inset-x-2 top-14 z-30 rounded-lg border border-border bg-surface shadow-md sm:absolute sm:inset-x-auto sm:right-0 sm:top-auto sm:mt-1 sm:w-[380px]">
          <div className="flex h-12 items-center justify-between border-b border-border px-4">
            <h2 className="text-base font-semibold">Notifications</h2>
            <Button variant="link" className="text-sm" disabled={unread === 0} loading={markAll.isPending} onClick={() => markAll.mutate()}>
              Mark all as read
            </Button>
          </div>
          <ul className="max-h-96 overflow-y-auto">
            {q.isPending ? (
              <li className="px-4 py-6 text-center text-sm text-muted">Loading notifications</li>
            ) : q.isError ? (
              <li className="px-4 py-6 text-center text-sm text-danger">Could not load notifications.</li>
            ) : items.length === 0 ? (
              <li className="px-4 py-8 text-center text-sm text-muted">You have no notifications.</li>
            ) : (
              items.slice(0, 8).map((n) => {
                const content = (
                  <>
                    <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", n.read ? "bg-transparent" : "bg-primary")} aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className={cn("block truncate text-sm", n.read ? "text-ink-2" : "font-medium text-ink")}>{n.title}</span>
                      {n.body && <span className="block truncate text-xs text-muted">{n.body}</span>}
                      <span className="tabular block text-xs text-muted">{formatRelativeTime(n.created_at)}</span>
                    </span>
                    {!n.read && <span className="sr-only">Unread</span>}
                  </>
                );
                const cls = cn("flex w-full items-start gap-2.5 border-b border-border px-4 py-2.5 text-left last:border-b-0 hover:bg-hover", !n.read && "bg-primary-subtle");
                const onClick = () => {
                  if (!n.read) markOne.mutate(n.notification_id);
                  setOpen(false);
                };
                return (
                  <li key={n.notification_id}>
                    {n.link ? (
                      <Link href={n.link} onClick={onClick} className={cls}>{content}</Link>
                    ) : (
                      <button type="button" onClick={onClick} className={cls}>{content}</button>
                    )}
                  </li>
                );
              })
            )}
          </ul>
          <div className="border-t border-border bg-subtle px-4 py-2.5 text-center">
            <Link href="/dashboard/notifications" onClick={() => setOpen(false)} className="text-sm font-medium text-primary hover:underline">
              View all
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

/** Where the global search sends the query, per role. Target pages read `?q=`. */
function searchTarget(role: Role): { href: string; placeholder: string } {
  if (role === "business") return { href: "/dashboard/investors", placeholder: "Search investors" };
  if (role === "investor") return { href: "/dashboard/discover", placeholder: "Search businesses" };
  return { href: "/dashboard/admin/businesses", placeholder: "Search businesses" };
}

function GlobalSearch({ role }: { role: Role }) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [value, setValue] = useState("");
  const t = searchTarget(role);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (window.matchMedia("(min-width: 1024px)").matches) inputRef.current?.focus();
        else setMobileOpen(true);
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = value.trim();
    router.push(q ? `${t.href}?q=${encodeURIComponent(q)}` : t.href);
    setMobileOpen(false);
  };
  const field = (autoFocus?: boolean, ref?: React.Ref<HTMLInputElement>) => (
    <div className="relative w-full">
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" strokeWidth={1.75} aria-hidden />
      <input
        ref={ref}
        type="search"
        autoFocus={autoFocus}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={t.placeholder}
        aria-label={t.placeholder}
        className="h-9 w-full rounded-md border border-border-strong bg-surface pl-9 pr-14 text-base text-ink placeholder:text-faint hover:border-faint focus:border-primary focus:outline-none focus:ring-3 focus:ring-primary/15"
      />
      <kbd className="pointer-events-none absolute right-2 top-1/2 hidden -translate-y-1/2 rounded-sm border border-border px-1.5 text-xs text-muted lg:inline">Ctrl K</kbd>
    </div>
  );
  return (
    <>
      <form role="search" onSubmit={submit} className="hidden w-80 lg:block">
        {field(false, inputRef)}
      </form>
      <button
        type="button"
        onClick={() => setMobileOpen(true)}
        className="inline-flex size-9 items-center justify-center rounded-md text-ink-2 hover:bg-hover lg:hidden"
        aria-label={t.placeholder}
      >
        <Search className="size-4" strokeWidth={1.75} aria-hidden />
      </button>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 bg-surface lg:hidden" role="dialog" aria-modal="true" aria-label={t.placeholder}>
          <form role="search" onSubmit={submit} className="flex h-14 items-center gap-2 border-b border-border px-4">
            {field(true)}
            <Button variant="ghost" size="sm" onClick={() => setMobileOpen(false)}>
              Cancel
            </Button>
          </form>
        </div>
      )}
    </>
  );
}

/** Breadcrumbs derived from the path, shown at depth >= 2 (spec 3.15). */
function useAutoCrumbs(role: Role, pathname: string): Crumb[] {
  const root = role === "admin" ? "/dashboard/admin" : "/dashboard";
  if (!pathname.startsWith(root + "/")) return [];
  const rest = pathname.slice(root.length + 1).split("/").filter(Boolean);
  if (rest.length < 2) return [];
  const crumbs: Crumb[] = [];
  let href = root;
  rest.forEach((seg, i) => {
    href += "/" + seg;
    const nav = NAV[role].find((n) => n.href === href)?.label;
    const parentAlias: Record<string, { label: string; href: string }> = {
      businesses: role === "investor" ? { label: "Discover Businesses", href: "/dashboard/discover" } : { label: "Businesses", href: "/dashboard/admin/businesses" },
    };
    if (!nav && parentAlias[seg] && i === 0) {
      crumbs.push(parentAlias[seg]);
      return;
    }
    const label = nav ?? (/^\d+$/.test(seg) ? `#${seg}` : humanize(decodeURIComponent(seg).replace(/-/g, "_")));
    crumbs.push({ label, href: i < rest.length - 1 ? href : undefined });
  });
  return crumbs;
}

/* ------------------------------------------------------------------ Shell */

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, status } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsedState] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const drawerRef = useRef<HTMLDivElement>(null);
  const menuBtnRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let stored = false;
    try {
      stored = localStorage.getItem(COLLAPSE_KEY) === "1";
    } catch {
      /* storage unavailable */
    }
    if (stored) queueMicrotask(() => setCollapsedState(true));
  }, []);
  const setCollapsed = useCallback((c: boolean) => {
    setCollapsedState(c);
    try {
      localStorage.setItem(COLLAPSE_KEY, c ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
  }, []);

  useEffect(() => {
    if (status === "anonymous") router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [status, router, pathname]);

  useEffect(() => {
    if (user?.role === "admin" && pathname === "/dashboard") router.replace("/dashboard/admin");
  }, [user, pathname, router]);

  // Drawer: close on route change, Escape; trap focus; return focus to the menu button.
  const [drawerPath, setDrawerPath] = useState(pathname);
  if (drawerPath !== pathname) {
    setDrawerPath(pathname);
    setDrawer(false);
  }
  useEffect(() => {
    if (!drawer) return;
    const el = drawerRef.current;
    el?.querySelector<HTMLElement>("a, button")?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setDrawer(false);
      if (e.key === "Tab" && el) {
        const f = Array.from(el.querySelectorAll<HTMLElement>("a, button"));
        if (!f.length) return;
        const first = f[0];
        const last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener("keydown", onKey);
    const btn = menuBtnRef.current;
    return () => {
      document.removeEventListener("keydown", onKey);
      btn?.focus();
    };
  }, [drawer]);

  const crumbs = useAutoCrumbs(user?.role ?? "business", pathname);

  if (status === "loading" || status === "anonymous") {
    return (
      <div className="mx-auto w-full max-w-md p-8">
        <LoadingBlock rows={2} label="Checking your session" />
      </div>
    );
  }
  if (status === "error" || !user) {
    return (
      <div className="mx-auto w-full max-w-lg p-8" role="alert">
        <h1 className="text-lg font-semibold">Could not verify your session</h1>
        <p className="mt-1 text-sm text-muted">The server is unreachable. Check your connection and reload.</p>
        <Button variant="secondary" size="sm" className="mt-4" onClick={() => location.reload()}>
          Reload
        </Button>
      </div>
    );
  }

  const allowed = canAccess(user.role, pathname);

  return (
    <div className="flex min-h-screen bg-page">
      <aside
        aria-label="Sidebar"
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 flex-col border-r border-navy-border vb-sidebar transition-[width] duration-(--duration-base) ease-(--ease-standard) lg:flex",
          collapsed ? "w-(--sidebar-w-collapsed)" : "w-(--sidebar-w)",
        )}
      >
        <div className={cn("flex h-14 shrink-0 items-center px-4", collapsed && "justify-center px-2")}>
          <Wordmark collapsed={collapsed} />
        </div>
        <SidebarNav collapsed={collapsed} />
        <button
          type="button"
          onClick={() => setCollapsed(!collapsed)}
          className={cn(
            "mx-2 mb-2 flex h-9 items-center gap-3 rounded-md px-3 text-sm text-navy-text hover:bg-navy-hover hover:text-white focus-visible:outline-white",
            collapsed && "justify-center px-0",
          )}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-expanded={!collapsed}
        >
          <ChevronsLeft className={cn("size-4 transition-transform duration-(--duration-base)", collapsed && "rotate-180")} strokeWidth={1.75} aria-hidden />
          {!collapsed && "Collapse"}
        </button>
      </aside>

      {drawer && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-[rgb(15_23_42/0.45)]" onClick={() => setDrawer(false)} aria-hidden />
          <div ref={drawerRef} className="absolute inset-y-0 left-0 flex w-[280px] max-w-[85vw] flex-col vb-sidebar shadow-lg">
            <div className="flex h-14 shrink-0 items-center justify-between px-4">
              <Wordmark />
              <button
                type="button"
                onClick={() => setDrawer(false)}
                aria-label="Close navigation"
                className="inline-flex size-10 items-center justify-center rounded-md text-navy-text hover:bg-navy-hover hover:text-white focus-visible:outline-white"
              >
                <X className="size-4" strokeWidth={1.75} aria-hidden />
              </button>
            </div>
            <SidebarNav collapsed={false} drawer onNavigate={() => setDrawer(false)} />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-3 border-b border-border bg-surface/85 px-4 backdrop-blur-md md:px-6">
          <button
            ref={menuBtnRef}
            type="button"
            className="-ml-1 inline-flex size-10 items-center justify-center rounded-md text-ink-2 hover:bg-hover lg:hidden"
            onClick={() => setDrawer(true)}
            aria-label="Open navigation"
            aria-expanded={drawer}
          >
            <Menu className="size-5" strokeWidth={1.75} aria-hidden />
          </button>
          <div className="hidden min-w-0 flex-1 md:block">{crumbs.length >= 2 && <Breadcrumbs items={crumbs} />}</div>
          <div className="flex-1 md:hidden" />
          <div className="flex items-center gap-1 sm:gap-2">
            <GlobalSearch role={user.role} />
            <NotificationBell />
            <UserMenu />
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-(--container-content) flex-1 px-4 pb-10 pt-6 md:px-6 xl:px-8">
          {allowed ? children : <ForbiddenState />}
        </main>
      </div>
    </div>
  );
}
