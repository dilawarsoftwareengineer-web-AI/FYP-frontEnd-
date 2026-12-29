import type { Role } from "@/lib/api/types";

export interface NavItem {
  label: string;
  href: string;
  icon: string; // lucide icon key, resolved in the sidebar
  /** Sidebar section label (DESIGN_SPEC 3.13). Undefined = top ungrouped item. "bottom" = pinned to the bottom. */
  group?: string;
}

/** Role navigation per MasterPrompt Phase 5 / DESIGN_SPEC 3.13. Hidden items are also enforced by the backend. */
export const NAV: Record<Role, NavItem[]> = {
  business: [
    { label: "Overview", href: "/dashboard", icon: "home" },
    { label: "Business Profile", href: "/dashboard/business-profile", icon: "building", group: "Profile" },
    { label: "Financial Records", href: "/dashboard/financials", icon: "table", group: "Profile" },
    { label: "Version History", href: "/dashboard/versions", icon: "history", group: "Profile" },
    { label: "Document Verification", href: "/dashboard/verification", icon: "shield", group: "Trust" },
    { label: "Fundability Report", href: "/dashboard/fundability-report", icon: "file", group: "Trust" },
    { label: "Tier and Ranking", href: "/dashboard/ranking", icon: "trophy", group: "Trust" },
    { label: "Ratings and Reviews", href: "/dashboard/reviews", icon: "star", group: "Trust" },
    { label: "Interested Investors", href: "/dashboard/interested-investors", icon: "target", group: "Growth" },
    { label: "Discover Investors", href: "/dashboard/investors", icon: "search", group: "Growth" },
    { label: "Predictive Analytics", href: "/dashboard/analytics", icon: "chart", group: "Growth" },
    { label: "Messages", href: "/dashboard/messages", icon: "message", group: "Communication" },
    { label: "AI Assistant", href: "/dashboard/assistant", icon: "assistant", group: "Communication" },
    { label: "Settings", href: "/dashboard/settings", icon: "settings", group: "bottom" },
    { label: "Help", href: "/dashboard/help", icon: "help", group: "bottom" },
  ],
  investor: [
    { label: "Discovery Feed", href: "/dashboard/recommendations", icon: "target", group: "Deal flow" },
    { label: "Browse Businesses", href: "/dashboard/discover", icon: "search", group: "Deal flow" },
    { label: "Rankings", href: "/dashboard/rankings", icon: "trophy", group: "Deal flow" },
    { label: "Compare", href: "/dashboard/compare", icon: "columns", group: "Deal flow" },
    { label: "My Profile & Preferences", href: "/dashboard/investor-profile", icon: "sliders", group: "Profile" },
    { label: "Portfolio Showcase", href: "/dashboard/portfolio", icon: "briefcase", group: "Profile" },
    { label: "Reviews", href: "/dashboard/reviews", icon: "star", group: "Profile" },
    { label: "Messages", href: "/dashboard/messages", icon: "message", group: "Communication" },
    { label: "AI Assistant", href: "/dashboard/assistant", icon: "assistant", group: "Communication" },
    { label: "Settings", href: "/dashboard/settings", icon: "settings", group: "bottom" },
    { label: "Help", href: "/dashboard/help", icon: "help", group: "bottom" },
  ],
  admin: [
    { label: "Overview", href: "/dashboard/admin", icon: "home" },
    { label: "Users", href: "/dashboard/admin/users", icon: "users", group: "People" },
    { label: "Businesses", href: "/dashboard/admin/businesses", icon: "building", group: "People" },
    { label: "Investors", href: "/dashboard/admin/investors", icon: "briefcase", group: "People" },
    { label: "Document Verification", href: "/dashboard/admin/verification", icon: "shield", group: "Trust and safety" },
    { label: "Taxpayer List", href: "/dashboard/admin/atl", icon: "table", group: "Trust and safety" },
    { label: "Fraud Alerts", href: "/dashboard/admin/fraud", icon: "alert", group: "Trust and safety" },
    { label: "Review Moderation", href: "/dashboard/admin/moderation", icon: "star", group: "Trust and safety" },
    { label: "Profile and Review Reports", href: "/dashboard/admin/reports", icon: "flag", group: "Trust and safety" },
    { label: "Audit Logs", href: "/dashboard/admin/audit", icon: "history", group: "Trust and safety" },
    { label: "Rankings", href: "/dashboard/rankings", icon: "trophy", group: "Insights" },
    { label: "Platform Analytics", href: "/dashboard/admin/analytics", icon: "chart", group: "Insights" },
    { label: "Prediction Models", href: "/dashboard/admin/models", icon: "cpu", group: "Insights" },
    { label: "Background Jobs", href: "/dashboard/admin/jobs", icon: "cpu", group: "Insights" },
    { label: "AI Assistant", href: "/dashboard/assistant", icon: "assistant", group: "Insights" },
    { label: "Settings", href: "/dashboard/settings", icon: "settings", group: "bottom" },
    { label: "Help", href: "/dashboard/help", icon: "help", group: "bottom" },
  ],
};

/** Breadcrumb label for a dashboard path (nav label, else humanized segment). */
export function labelForPath(role: Role, href: string): string | undefined {
  return NAV[role].find((i) => i.href === href)?.label;
}

/** Which roles may open a given dashboard path. Longest prefix wins. */
const ACCESS: [string, Role[]][] = [
  ["/dashboard/admin", ["admin"]],
  ["/dashboard/business-profile", ["business"]],
  ["/dashboard/financials", ["business"]],
  ["/dashboard/versions", ["business"]],
  ["/dashboard/verification", ["business"]],
  ["/dashboard/investors", ["business", "admin"]],
  ["/dashboard/interested-investors", ["business"]],
  ["/dashboard/analytics", ["business"]],
  ["/dashboard/fundability-report", ["business"]],
  ["/dashboard/recommendations", ["investor"]],
  ["/dashboard/discover", ["investor", "admin"]],
  ["/dashboard/compare", ["investor"]],
  ["/dashboard/rankings", ["investor", "admin"]],
  ["/dashboard/ranking", ["business"]],
  ["/dashboard/investor-profile", ["investor"]],
  ["/dashboard/portfolio", ["investor"]],
  ["/dashboard/businesses", ["investor", "admin"]],
  ["/dashboard/notifications", ["business", "investor", "admin"]],
  ["/dashboard/messages", ["business", "investor"]],
  ["/dashboard/reviews", ["business", "investor"]],
  ["/dashboard", ["business", "investor", "admin"]],
];

export function rolesForPath(pathname: string): Role[] {
  let best: [string, Role[]] | null = null;
  for (const entry of ACCESS) {
    const [prefix] = entry;
    if (pathname === prefix || pathname.startsWith(prefix + "/")) {
      if (!best || prefix.length > best[0].length) best = entry;
    }
  }
  return best ? best[1] : [];
}

export function canAccess(role: Role, pathname: string): boolean {
  return rolesForPath(pathname).includes(role);
}

export function isActive(pathname: string, href: string): boolean {
  if (href === "/dashboard" || href === "/dashboard/admin") return pathname === href;
  return pathname === href || pathname.startsWith(href + "/");
}
