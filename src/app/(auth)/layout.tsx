import Link from "next/link";
import { Logo } from "@/components/layout/marketing-header";

const FACTS = [
  "Business documents are checked with OCR and scored from 0 to 100.",
  "Investors see the reasons behind every recommendation.",
  "Analytics are drawn only from records businesses enter.",
];

/** DESIGN_SPEC 4.2: navy value panel at >=1024px, form column max-w 400. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen bg-surface">
      <aside className="hidden w-[40%] max-w-xl flex-col justify-between bg-navy px-12 py-12 text-white lg:flex" aria-label="About VentureBridge">
        <Link href="/" className="text-md font-semibold tracking-tight hover:underline">VentureBridge</Link>
        <div>
          <p className="text-2xl font-semibold tracking-tight">Verified business information for investment decisions.</p>
          <ul className="mt-8 space-y-4">
            {FACTS.map((f) => (
              <li key={f} className="flex gap-3 text-md text-white/80">
                <span aria-hidden className="mt-2.5 size-1.5 shrink-0 rounded-full bg-white/60" />
                {f}
              </li>
            ))}
          </ul>
        </div>
        <p className="text-sm text-white/60">VentureBridge does not guarantee funding or returns.</p>
      </aside>
      <main id="main" className="flex flex-1 items-start justify-center px-4 py-10 sm:items-center sm:px-6 sm:py-16">
        <div className="w-full max-w-[400px]">
          <div className="mb-8 lg:hidden">
            <Logo />
          </div>
          {children}
        </div>
      </main>
    </div>
  );
}
