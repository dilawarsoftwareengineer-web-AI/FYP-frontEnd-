import Link from "next/link";
import { buttonClasses } from "@/components/ui/button";

export interface Section {
  heading: string;
  body: React.ReactNode;
}

/** Shared layout for public information pages (Phase 4). */
export function ContentPage({
  eyebrow,
  title,
  intro,
  sections,
  cta,
}: {
  eyebrow?: string;
  title: string;
  intro: string;
  sections: Section[];
  cta?: { href: string; label: string };
}) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6 sm:py-16">
      {eyebrow && <p className="text-sm font-medium text-primary">{eyebrow}</p>}
      <h1 className="mt-1 text-3xl font-semibold tracking-tight text-ink">{title}</h1>
      <p className="mt-3 text-base text-muted">{intro}</p>
      <div className="mt-10 space-y-8">
        {sections.map((s) => (
          <section key={s.heading}>
            <h2 className="text-lg font-semibold">{s.heading}</h2>
            <div className="mt-2 space-y-2 text-sm leading-6 text-ink/90">{s.body}</div>
          </section>
        ))}
      </div>
      {cta && (
        <Link href={cta.href} className={buttonClasses("primary", "md", "mt-10")}>
          {cta.label}
        </Link>
      )}
    </div>
  );
}
