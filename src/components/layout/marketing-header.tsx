"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";
import { Logo } from "@/components/layout/logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth, homeForRole } from "@/providers/auth-provider";

const LINKS = [
  { href: "/explore", label: "Discover Businesses" },
  { href: "/how-it-works", label: "How It Works" },
  { href: "/for-investors", label: "For Investors" },
  { href: "/for-businesses", label: "For Businesses" },
  { href: "/about", label: "About" },
];

/** Also reachable from the compact menu (and the footer). */
const MORE = [{ href: "/faq", label: "FAQ" }];

export function MarketingHeader() {
  const { user } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-page/90 backdrop-blur-md">
      <div className="mx-auto grid h-16 max-w-(--container-content) grid-cols-[1fr_auto] items-center px-4 sm:px-6 xl:grid-cols-[1fr_auto_1fr] lg:h-18 lg:px-8">
        <Logo />
        <nav aria-label="Primary" className="hidden items-center gap-1 xl:flex">
          {LINKS.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              aria-current={pathname === l.href ? "page" : undefined}
              className="rounded-full px-3 py-1.5 text-base font-medium text-ink-2 transition-colors hover:bg-hover hover:text-ink aria-[current=page]:text-ink"
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="hidden items-center justify-end gap-2 xl:flex">
          <ThemeToggle />
          {user ? (
            <Link href={homeForRole(user.role)} className={buttonClasses("primary", "md")}>
              Go to dashboard
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonClasses("ghost", "md", "text-ink hover:bg-hover")}>Sign In</Link>
              <Link href="/register" className={buttonClasses("primary", "md")}>Get Started</Link>
            </>
          )}
        </div>
        <button
          type="button"
          className="justify-self-end rounded-full p-2 text-ink hover:bg-hover xl:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
        </button>
      </div>
      {open && (
        <nav aria-label="Mobile" className="border-t border-border bg-page px-4 pb-4 pt-2 xl:hidden">
          {[...LINKS, ...MORE].map((l) => (
            <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="block py-2.5 text-base font-medium text-ink">
              {l.label}
            </Link>
          ))}
          <div className="mt-2 flex items-center gap-2">
            <ThemeToggle />
            {user ? (
              <Link href={homeForRole(user.role)} className={buttonClasses("primary", "lg", "flex-1")}>Go to dashboard</Link>
            ) : (
              <>
                <Link href="/login" className={buttonClasses("secondary", "lg", "flex-1")}>Sign In</Link>
                <Link href="/register" className={buttonClasses("primary", "lg", "flex-1")}>Get Started</Link>
              </>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
