import { Logo } from "@/components/layout/logo";

const FACTS = [
  "Business documents are checked with OCR and scored from 0 to 100.",
  "Investors see the reasons behind every recommendation.",
  "Messages between matched parties are end-to-end encrypted.",
];

/** Split sign-in screen: a quiet summary of the product beside the form. One column below 1024px. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-surface lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <aside className="flex flex-col justify-between border-border px-4 pt-6 sm:px-8 lg:border-r lg:bg-subtle lg:p-12" aria-label="About VentureBridge">
        <Logo />
        <div className="hidden max-w-md lg:block">
          <p className="text-2xl font-bold text-ink">Verified business information for investment decisions.</p>
          <ul className="mt-6 divide-y divide-border border-y border-border">
            {FACTS.map((text) => (
              <li key={text} className="py-3 text-base text-ink-2">{text}</li>
            ))}
          </ul>
        </div>
        <p className="hidden text-sm text-muted lg:block">VentureBridge does not guarantee funding or returns.</p>
      </aside>
      <main id="main" className="flex items-start justify-center px-4 py-8 sm:px-8 lg:items-center">
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  );
}
