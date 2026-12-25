import { FileCheck2, MessageSquareLock, Target } from "lucide-react";
import { Logo } from "@/components/layout/logo";

const FACTS = [
  { icon: FileCheck2, text: "Business documents are checked with OCR and scored from 0 to 100." },
  { icon: Target, text: "Investors see the reasons behind every recommendation." },
  { icon: MessageSquareLock, text: "Messages between matched parties are end-to-end encrypted." },
];

/** Brand story beside a floating form panel, on the same gradient as the home page. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="vb-aurora relative min-h-screen overflow-clip">
      {/* Orbital rings, echoing the hero artwork. */}
      <div aria-hidden className="pointer-events-none absolute -bottom-72 -left-60 hidden lg:block">
        <span className="block size-[760px] rounded-full border border-white/12" />
        <span className="absolute inset-24 rounded-full border border-white/12" />
        <span className="absolute inset-48 rounded-full border border-white/12" />
      </div>
      <div className="relative mx-auto flex min-h-screen max-w-(--container-content) flex-col px-4 py-6 sm:px-6 lg:grid lg:grid-cols-[1fr_minmax(0,500px)] lg:gap-16 lg:px-8 lg:py-8">
        <aside className="flex flex-col justify-between lg:pb-10" aria-label="About VentureBridge">
          <Logo />
          <div className="hidden max-w-xl text-white lg:block">
            <p className="font-display text-[2.5rem] leading-[3rem] font-extrabold tracking-tight">Verified business information for investment decisions.</p>
            <ul className="mt-8 space-y-4">
              {FACTS.map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-center gap-4 text-md text-white/90">
                  <span aria-hidden className="flex size-11 shrink-0 items-center justify-center rounded-md border border-white/15 bg-navy/70 shadow-lg">
                    <Icon className="size-5" strokeWidth={1.75} />
                  </span>
                  {text}
                </li>
              ))}
            </ul>
            <p className="mt-8 text-sm text-white/70">VentureBridge does not guarantee funding or returns.</p>
          </div>
        </aside>
        <main id="main" className="flex flex-1 items-start justify-center pt-8 pb-6 sm:items-center sm:pt-6 lg:justify-end lg:py-0">
          <div className="vb-rise w-full max-w-[500px] rounded-xl border border-white/60 bg-surface/97 p-5 shadow-lg backdrop-blur-xl sm:p-10">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
