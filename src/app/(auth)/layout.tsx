import { Logo } from "@/components/layout/logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { HeroPreview } from "../(marketing)/_components/hero-preview";

/** Split sign-in screen: a labelled product preview beside the form. One column below 1024px. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-surface lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <aside className="flex flex-col justify-between border-border px-4 pt-6 sm:px-8 lg:border-r lg:bg-subtle lg:p-12" aria-label="About VentureBridge">
        <div className="flex items-center justify-between gap-3">
          <Logo />
          <ThemeToggle />
        </div>
        <div className="hidden w-full max-w-md py-8 lg:block">
          <p className="mb-6 text-2xl font-bold text-ink">Verified business information for investment decisions.</p>
          <HeroPreview />
        </div>
        <p className="hidden text-sm text-muted lg:block">VentureBridge does not guarantee funding or returns.</p>
      </aside>
      <main id="main" className="flex items-start justify-center px-4 py-8 sm:px-8 lg:items-center">
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  );
}
