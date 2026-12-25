"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";
import { Logo } from "@/components/layout/logo";
import { useAuth, homeForRole } from "@/providers/auth-provider";
import { cn } from "@/lib/utils";

const LINKS = [
  { href: "/", label: "Home" },
  { href: "/explore", label: "Explore Businesses" },
  { href: "/how-it-works", label: "How It Works" },
];

/** Audience pages that stay reachable from the compact menu (all are also in the footer). */
const MORE = [
  { href: "/for-businesses", label: "For Businesses" },
  { href: "/for-investors", label: "For Investors" },
  { href: "/about", label: "About" },
  { href: "/faq", label: "FAQ" },
];

const DARK_PILL = "bg-navy text-white shadow-[0_8px_24px_rgb(16_19_35/0.3)] hover:bg-navy-hover active:bg-navy-active";

export function MarketingHeader() {
  const { user } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Over the home hero the bar is transparent; once scrolled (or on inner pages) it turns to frosted ivory.
  const solid = scrolled || open || pathname !== "/";

  return (
    <header
      className={cn(
        "sticky top-0 z-30 border-b transition-[background-color,border-color,box-shadow] duration-(--duration-slow)",
        solid ? "border-border bg-page/90 shadow-xs backdrop-blur-md" : "border-transparent bg-transparent",
      )}
    >
      <div className="mx-auto grid h-16 max-w-(--container-content) grid-cols-[1fr_auto] items-center px-4 sm:px-6 md:grid-cols-[1fr_auto_1fr] lg:h-18 lg:px-8">
        <Logo />
        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {LINKS.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              aria-current={pathname === l.href ? "page" : undefined}
              className="rounded-full px-3 py-1.5 text-base font-medium text-ink-2 transition-colors hover:bg-white/55 hover:text-ink aria-[current=page]:text-ink"
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="hidden items-center justify-end gap-2 md:flex">
          {user ? (
            <Link href={homeForRole(user.role)} className={buttonClasses("primary", "md", DARK_PILL)}>
              Go to dashboard
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonClasses("ghost", "md", "text-ink hover:bg-white/55")}>Log In</Link>
              <Link href="/register" className={buttonClasses("primary", "lg", DARK_PILL)}>Join Now</Link>
            </>
          )}
        </div>
        <button
          type="button"
          className="justify-self-end rounded-full p-2 text-ink hover:bg-white/55 md:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
        </button>
      </div>
      {open && (
        <nav aria-label="Mobile" className="border-t border-border bg-page px-4 pb-4 pt-2 md:hidden">
          {[...LINKS, ...MORE].map((l) => (
            <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="block py-2.5 text-base font-medium text-ink">
              {l.label}
            </Link>
          ))}
          <div className="mt-2 flex gap-2">
            {user ? (
              <Link href={homeForRole(user.role)} className={buttonClasses("primary", "lg", cn(DARK_PILL, "flex-1"))}>Go to dashboard</Link>
            ) : (
              <>
                <Link href="/login" className={buttonClasses("secondary", "lg", "flex-1")}>Log In</Link>
                <Link href="/register" className={buttonClasses("primary", "lg", cn(DARK_PILL, "flex-1"))}>Join Now</Link>
              </>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
