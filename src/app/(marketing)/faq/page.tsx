import Link from "next/link";
import { buttonClasses } from "@/components/ui/button";
import { FaqAccordion } from "../_components/faq-accordion";
import { FAQ_BUSINESS, FAQ_GENERAL, FAQ_INVESTOR } from "../_components/faq-data";

export const metadata = { title: "FAQ" };

const GROUPS = [
  { id: "general", title: "General", items: FAQ_GENERAL },
  { id: "businesses", title: "For businesses", items: FAQ_BUSINESS },
  { id: "investors", title: "For investors", items: FAQ_INVESTOR },
];

export default function FaqPage() {
  return (
    <div className="mx-auto max-w-(--container-prose) px-4 py-12 sm:px-6 lg:py-20">
      <p className="text-sm font-medium text-primary">Help</p>
      <h1 className="mt-1 text-[1.875rem] leading-[2.375rem] font-semibold tracking-tight text-ink lg:text-3xl">Frequently asked questions</h1>
      <p className="mt-3 text-md text-ink-2">Answers to common questions about accounts, verification, matching and privacy.</p>
      <nav aria-label="FAQ sections" className="mt-6 flex flex-wrap gap-2">
        {GROUPS.map((g) => (
          <a key={g.id} href={`#${g.id}`} className={buttonClasses("secondary", "sm")}>
            {g.title}
          </a>
        ))}
      </nav>
      {GROUPS.map((g) => (
        <section key={g.id} id={g.id} aria-labelledby={`${g.id}-h`} className="mt-10 scroll-mt-24">
          <h2 id={`${g.id}-h`} className="mb-2 text-lg font-semibold text-ink">{g.title}</h2>
          <FaqAccordion items={g.items} />
        </section>
      ))}
      <div className="mt-12 rounded-lg border border-border bg-surface p-6">
        <h2 className="text-md font-semibold text-ink">Did not find your answer?</h2>
        <p className="mt-1 text-base text-ink-2">Contact the platform operator for account, verification or data-deletion requests.</p>
        <Link href="/contact" className={buttonClasses("secondary", "md", "mt-4")}>Contact us</Link>
      </div>
    </div>
  );
}
