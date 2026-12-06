import Link from "next/link";

const COLS = [
  { title: "Platform", links: [["/for-businesses", "For Businesses"], ["/for-investors", "For Investors"], ["/how-it-works", "How It Works"]] },
  { title: "Company", links: [["/about", "About"], ["/faq", "FAQ"], ["/contact", "Contact"]] },
  { title: "Legal", links: [["/privacy", "Privacy Policy"], ["/terms", "Terms of Use"]] },
];

export function MarketingFooter() {
  return (
    <footer className="border-t border-border bg-surface">
      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-10 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
        <div>
          <p className="font-semibold">VentureBridge</p>
          <p className="mt-2 text-sm text-muted">
            An investment discovery platform for Pakistani businesses and investors. VentureBridge does not provide
            financial advice, guarantee funding, or verify records against government databases.
          </p>
        </div>
        {COLS.map((c) => (
          <div key={c.title}>
            <p className="text-sm font-semibold">{c.title}</p>
            <ul className="mt-2 space-y-1.5">
              {c.links.map(([href, label]) => (
                <li key={href}>
                  <Link href={href} className="text-sm text-muted hover:text-ink">{label}</Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-border py-4 text-center text-xs text-muted">VentureBridge final year project.</div>
    </footer>
  );
}
