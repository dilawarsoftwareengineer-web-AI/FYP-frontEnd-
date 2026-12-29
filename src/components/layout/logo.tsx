import Image from "next/image";
import Link from "next/link";
import { cn } from "@/lib/utils";

/** The bridge from the VentureBridge logo on a white tile, so it reads on light and dark surfaces. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <span className={cn("flex size-9 shrink-0 items-center justify-center rounded-md bg-white p-0.5", className)} aria-hidden>
      <Image src="/logo-icon.png" alt="" width={192} height={192} className="size-full" />
    </span>
  );
}

/**
 * Header form: the investor, bridge and entrepreneur artwork with the name beside it.
 * The "light" tone (dark backgrounds) shows the complete logo, tagline included, on a white card.
 */
export function Logo({ tone = "dark", className }: { tone?: "dark" | "light"; className?: string }) {
  if (tone === "light") {
    return (
      <Link href="/" className={cn("inline-block rounded-lg bg-white p-4 focus-visible:outline-white", className)}>
        <Image src="/logo-full.png" alt="VentureBridge: verified startups, matched investors" width={640} height={471} className="h-auto w-52" />
      </Link>
    );
  }
  return (
    <Link href="/" className={cn("flex items-center gap-2 rounded-md font-display text-md font-extrabold tracking-tight text-[light-dark(#123a6b,#dbe6ff)]", className)}>
      <Image src="/logo-wide.png" alt="" width={440} height={130} className="h-8 w-auto rounded-md bg-[light-dark(transparent,#ffffff)] sm:h-9" loading="eager" />
      <span>VentureBridge</span>
    </Link>
  );
}
