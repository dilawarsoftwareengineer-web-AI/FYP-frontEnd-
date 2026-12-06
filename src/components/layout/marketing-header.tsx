"use client";

import Link from "next/link";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";
import { useAuth, homeForRole } from "@/providers/auth-provider";

const LINKS = [
  { href: "/for-businesses", label: "For Businesses" },
  { href: "/for-investors", label: "For Investors" },
  { href: "/how-it-works", label: "How It Works" },
  { href: "/about", label: "About" },
  { href: "/faq", label: "FAQ" },
];

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2 font-semibold text-ink">
      <span className="flex h-8 w-8 items-center justify-center rounded-md bg-navy text-sm text-white">VB</span>
      <span>VentureBridge</span>
    </Link>
  );
}

export function MarketingHeader() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Logo />
        <nav aria-label="Primary" className="hidden items-center gap-6 md:flex">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} className="text-sm text-muted hover:text-ink">
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="hidden items-center gap-2 md:flex">
          {user ? (
            <Link href={homeForRole(user.role)} className={buttonClasses("primary")}>
              Go to dashboard
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonClasses("ghost")}>Log in</Link>
              <Link href="/register" className={buttonClasses("primary")}>Create account</Link>
            </>
          )}
        </div>
        <button
          type="button"
          className="rounded-md p-2 md:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? <X className="h-5 w-5" aria-hidden /> : <Menu className="h-5 w-5" aria-hidden />}
        </button>
      </div>
      {open && (
        <nav aria-label="Mobile" className="border-t border-border px-4 pb-4 md:hidden">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} onClick={() => setOpen(false)} className="block py-2 text-sm">
              {l.label}
            </Link>
          ))}
          <div className="mt-2 flex gap-2">
            {user ? (
              <Link href={homeForRole(user.role)} className={buttonClasses("primary", "sm")}>Go to dashboard</Link>
            ) : (
              <>
                <Link href="/login" className={buttonClasses("secondary", "sm")}>Log in</Link>
                <Link href="/register" className={buttonClasses("primary", "sm")}>Create account</Link>
              </>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
