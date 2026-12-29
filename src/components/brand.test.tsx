import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { Orbit } from "@/components/brand/orbit";
import { Logo } from "@/components/layout/logo";
import { MarketingFooter } from "@/components/layout/marketing-footer";
import { MarketingHeader } from "@/components/layout/marketing-header";
import { KpiTile, StatusBadge, TierBadge, VerificationBadge, statusTone } from "@/components/shared/misc";

const state = vi.hoisted(() => ({ user: null as null | { role: string }, path: "/" }));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => <a href={href} {...rest}>{children}</a>,
}));
vi.mock("next/navigation", () => ({ usePathname: () => state.path, useRouter: () => ({ replace: vi.fn() }) }));
vi.mock("@/providers/auth-provider", () => ({
  useAuth: () => ({ user: state.user }),
  homeForRole: (r: string) => (r === "admin" ? "/dashboard/admin" : "/dashboard"),
}));

describe("brand components", () => {
  it("logo links home", () => {
    render(<Logo />);
    expect(screen.getByRole("link", { name: "VentureBridge" })).toHaveAttribute("href", "/");
  });
  it("hero artwork has one text alternative and no invented statistics", () => {
    const { container } = render(<Orbit />);
    expect(screen.getByRole("img", { name: /AI-powered matching/i })).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/\d+\s*(k\+|\+|%)/i);
  });
  it("header offers log in and join to visitors", () => {
    state.user = null;
    render(<MarketingHeader />);
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getAllByRole("link").map((a) => a.getAttribute("href"))).toEqual(["/explore", "/how-it-works", "/for-investors", "/for-businesses", "/about"]);
    expect(screen.getByRole("link", { name: "Sign In" })).toHaveAttribute("href", "/login");
    expect(screen.getByRole("link", { name: "Get Started" })).toHaveAttribute("href", "/register");
  });
  it("header sends a signed-in user to their dashboard", () => {
    state.user = { role: "admin" };
    render(<MarketingHeader />);
    expect(screen.getByRole("link", { name: "Go to dashboard" })).toHaveAttribute("href", "/dashboard/admin");
  });
  it("mobile menu opens and closes", () => {
    state.user = null;
    render(<MarketingHeader />);
    fireEvent.click(screen.getByRole("button", { name: "Open menu" }));
    expect(screen.getByRole("navigation", { name: "Mobile" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close menu" }));
    expect(screen.queryByRole("navigation", { name: "Mobile" })).not.toBeInTheDocument();
  });
  it("footer keeps every public page reachable", () => {
    render(<MarketingFooter />);
    const hrefs = screen.getAllByRole("link").map((a) => a.getAttribute("href"));
    for (const h of ["/for-businesses", "/for-investors", "/how-it-works", "/about", "/faq", "/contact", "/privacy", "/terms"]) {
      expect(hrefs).toContain(h);
    }
  });
});

describe("dashboard indicators", () => {
  it("verification and tier badges cover unknown values", () => {
    render(<><VerificationBadge badge="verified" /><VerificationBadge badge={null} /><TierBadge tier={null} /><StatusBadge status={undefined} /></>);
    for (const t of ["Verified", "Unverified", "Awaiting classification", "Not available"]) expect(screen.getByText(t)).toBeInTheDocument();
    expect(statusTone("rejected")).toBe("danger");
    expect(statusTone("something-else")).toBe("neutral");
  });
  it("KPI tile shows Not available instead of an empty value", () => {
    render(<KpiTile label="Runway" value={null} />);
    expect(screen.getByText("Not available")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "About Runway" })).toBeInTheDocument();
  });
});
