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
    <>
      <div className="vb-wash border-b border-border">
        <div className="vb-rise mx-auto max-w-(--container-prose) px-4 py-12 sm:px-6 sm:py-16">
          {eyebrow && <p className="text-sm font-semibold text-primary">{eyebrow}</p>}
          <h1 className="mt-1 text-[2rem] leading-[2.5rem] font-extrabold text-ink lg:text-3xl">{title}</h1>
          <p className="mt-3 text-md text-ink-2">{intro}</p>
        </div>
      </div>
      <div className="mx-auto max-w-(--container-prose) px-4 py-10 text-md sm:px-6 sm:py-16">
      <div className="space-y-8">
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
    </>
  );
}
