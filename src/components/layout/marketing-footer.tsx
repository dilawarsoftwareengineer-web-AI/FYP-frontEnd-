import Link from "next/link";
import { Logo } from "@/components/layout/logo";

const COLS = [
  { title: "Platform", links: [["/for-businesses", "For Businesses"], ["/for-investors", "For Investors"], ["/how-it-works", "How It Works"]] },
  { title: "Company", links: [["/about", "About"], ["/faq", "FAQ"], ["/contact", "Contact"]] },
  { title: "Legal", links: [["/privacy", "Privacy Policy"], ["/terms", "Terms of Use"]] },
];

export function MarketingFooter() {
  return (
    <footer className="bg-navy text-navy-text">
      <div className="mx-auto grid max-w-(--container-content) gap-10 px-4 py-14 sm:grid-cols-2 sm:px-6 lg:grid-cols-[2fr_1fr_1fr_1fr] lg:px-8">
        <div>
          <Logo tone="light" />
          <p className="mt-4 max-w-sm text-sm text-navy-label">
            An investment discovery platform for Pakistani businesses and investors. VentureBridge does not provide
            financial advice, guarantee funding, or verify records against government databases.
          </p>
        </div>
        {COLS.map((c) => (
          <div key={c.title}>
            <p className="text-sm font-semibold text-white">{c.title}</p>
            <ul className="mt-3 space-y-2">
              {c.links.map(([href, label]) => (
                <li key={href}>
                  <Link href={href} className="rounded-sm text-sm text-navy-text hover:text-white focus-visible:outline-white">{label}</Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-navy-border py-5 text-center text-xs text-navy-label">VentureBridge final year project.</div>
    </footer>
  );
}
