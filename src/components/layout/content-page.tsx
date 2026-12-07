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
    <div className="mx-auto max-w-(--container-prose) px-4 py-12 text-md sm:px-6 sm:py-20">
      {eyebrow && <p className="text-sm font-medium text-primary">{eyebrow}</p>}
      <h1 className="mt-1 text-[1.875rem] leading-[2.375rem] font-semibold text-ink lg:text-3xl">{title}</h1>
      <p className="mt-3 text-md text-muted">{intro}</p>
      <div className="mt-10 space-y-8">
        {sections.map((s) => (
          <section key={s.heading}>
            <h2 className="text-lg font-semibold text-ink">{s.heading}</h2>
            <div className="mt-2 space-y-3 text-md leading-[1.625rem] text-ink-2">{s.body}</div>
          </section>
        ))}
      </div>
      {cta && (
        <Link href={cta.href} className={buttonClasses("primary", "lg", "mt-10")}>
          {cta.label}
        </Link>
      )}
    </div>
  );
}
