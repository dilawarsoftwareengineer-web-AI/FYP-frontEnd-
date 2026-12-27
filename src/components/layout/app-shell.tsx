"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell as AstryxAppShell } from "@astryxdesign/core/AppShell";
import { SideNav, SideNavHeading, SideNavItem, SideNavSection } from "@astryxdesign/core/SideNav";
import { TopNav } from "@astryxdesign/core/TopNav";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle, BarChart3, Bell, Bot, Briefcase, Building2, Columns3, Cpu, FileText, Flag, History, Home,
  LogOut, MessageSquare, Search, Settings, Shield, SlidersHorizontal, Star, Table2, Target, User, Users,
  type LucideIcon, Trophy } from "lucide-react";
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
  flag: Flag, cpu: Cpu, trophy: Trophy,
};

const COLLAPSE_KEY = "vb.sidebar.collapsed";

/* ------------------------------------------------------------------ Sidebar */

function navSections(items: NavItem[]) {
  const sections: { label?: string; items: NavItem[] }[] = [];
  for (const it of items) {
    const last = sections[sections.length - 1];
    if (last && last.label === it.group) last.items.push(it);
    else sections.push({ label: it.group, items: [it] });
  }
  return sections;
}

function Sidebar({ role, pathname, collapsed, onCollapsedChange }: {
  role: Role; pathname: string; collapsed: boolean; onCollapsedChange: (c: boolean) => void;
}) {
  const item = (i: NavItem) => {
    const Icon = ICONS[i.icon] ?? Home;
    return (
      <SideNavItem key={i.href} label={i.label} href={i.href} isSelected={isActive(pathname, i.href)}
        icon={<Icon className="size-4" strokeWidth={1.75} aria-hidden />} />
    );
  };
  const main = NAV[role].filter((i) => i.group !== "bottom");
  const bottom = NAV[role].filter((i) => i.group === "bottom");
  return (
    <SideNav
      header={<SideNavHeading heading="VentureBridge" headingHref="/" icon={<LogoMark />} />}
      collapsible={{ isCollapsed: collapsed, onCollapsedChange, buttonLabel: collapsed ? "Expand sidebar" : "Collapse sidebar" }}
    >
      {navSections(main).map((section, n) => (
        <SideNavSection key={section.label ?? `top-${n}`} title={section.label ?? "Main"} isHeaderHidden={!section.label}>
          {section.items.map(item)}
        </SideNavSection>
      ))}
      {bottom.length > 0 && (
        <SideNavSection title="Account" isHeaderHidden>
          {bottom.map(item)}
        </SideNavSection>
      )}
    </SideNav>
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
        <span className="flex size-8 items-center justify-center rounded-full bg-primary text-xs font-semibold text-on-primary">{getInitials(name)}</span>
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
          <span className="tabular absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-danger px-1 text-[10px] font-semibold text-on-danger">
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
    <AstryxAppShell
      height="auto"
      variant="surface"
      sideNav={<Sidebar role={user.role} pathname={pathname} collapsed={collapsed} onCollapsedChange={setCollapsed} />}
      topNav={
        <TopNav
          label="Page tools"
          startContent={crumbs.length >= 2 ? <Breadcrumbs items={crumbs} className="hidden md:block" /> : undefined}
          endContent={
            <div className="flex items-center gap-1 sm:gap-2">
              <GlobalSearch role={user.role} />
              <NotificationBell />
              <UserMenu />
            </div>
          }
        />
      }
    >
      <div id="main" className="mx-auto w-full max-w-(--container-content) px-4 pb-10 pt-6 md:px-6 xl:px-8">
        {allowed ? children : <ForbiddenState />}
      </div>
    </AstryxAppShell>
  );
}
