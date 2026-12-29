import Link from "next/link";
import type { LucideIcon } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/** Full-width section with spec padding (80 desktop / 48 mobile), alternating surface / page background. */
export function MSection({
  children,
  tone = "surface",
  className,
  labelledBy,
  inner,
}: {
  children: React.ReactNode;
  tone?: "surface" | "page";
  className?: string;
  labelledBy?: string;
  inner?: string;
}) {
  return (
    <section
      aria-labelledby={labelledBy}
      className={cn("border-b border-border", tone === "surface" ? "bg-surface" : "bg-page", className)}
    >
      <div className={cn("mx-auto max-w-(--container-content) px-4 py-12 sm:px-6 lg:px-8 lg:py-20", inner)}>{children}</div>
    </section>
  );
}

export function SectionHeading({ id, eyebrow, title, intro }: { id?: string; eyebrow?: string; title: string; intro?: string }) {
  return (
    <div className="max-w-2xl">
      {eyebrow && <p className="text-sm font-medium text-primary">{eyebrow}</p>}
      <h2 id={id} className="mt-1 text-xl font-bold tracking-tight text-ink sm:text-2xl">
        {title}
      </h2>
      {intro && <p className="mt-3 text-md text-ink-2">{intro}</p>}
    </div>
  );
}

/** Page intro for audience pages: H1 44/52 desktop, 30/38 mobile. */
export function PageIntro({ eyebrow, title, intro, children }: { eyebrow: string; title: string; intro: string; children?: React.ReactNode }) {
  return (
    <MSection tone="surface" className="vb-wash">
      <div className="vb-rise max-w-3xl">
        <p className="text-sm font-medium text-primary">{eyebrow}</p>
        <h1 className="mt-2 text-[2rem] leading-[2.5rem] font-extrabold tracking-tight text-ink lg:text-3xl">{title}</h1>
        <p className="mt-4 text-md text-ink-2 sm:text-lg sm:leading-8">{intro}</p>
        {children && <div className="mt-8">{children}</div>}
      </div>
    </MSection>
  );
}

export function CtaPair({
  primary,
  secondary,
  className,
}: {
  primary: { href: string; label: string };
  secondary?: { href: string; label: string };
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col gap-3 sm:flex-row", className)}>
      <Link href={primary.href} className={buttonClasses("primary", "lg", "w-full sm:w-auto")}>
        {primary.label}
      </Link>
      {secondary && (
        <Link href={secondary.href} className={buttonClasses("secondary", "lg", "w-full sm:w-auto")}>
          {secondary.label}
        </Link>
      )}
    </div>
  );
}

export interface Step {
  title: string;
  body: React.ReactNode;
}

/** Numbered steps: horizontal from 1024px, vertical list with connecting rule on mobile. */
export function Steps({ steps, cols = 4 }: { steps: Step[]; cols?: 3 | 4 | 5 }) {
  return (
    <ol
      className={cn(
        "mt-8 grid gap-6 sm:gap-8",
        cols === 3 && "lg:grid-cols-3",
        cols === 4 && "md:grid-cols-2 lg:grid-cols-4",
        cols === 5 && "md:grid-cols-2 lg:grid-cols-5",
      )}
    >
      {steps.map((s, i) => (
        <li key={s.title} className="flex gap-4 lg:flex-col lg:gap-3">
          <span
            aria-hidden
            className="tabular flex size-8 shrink-0 items-center justify-center rounded-full border border-border-strong bg-surface text-sm font-semibold text-ink"
          >
            {i + 1}
          </span>
          <div>
            <h3 className="text-md font-semibold text-ink">
              <span className="sr-only">Step {i + 1}: </span>
              {s.title}
            </h3>
            <div className="mt-1 text-base text-ink-2">{s.body}</div>
          </div>
        </li>
      ))}
    </ol>
  );
}

export interface Feature {
  icon: LucideIcon;
  title: string;
  body: React.ReactNode;
  points?: string[];
}

/** Alternating feature rows (not a card grid). The aside shows factual detail, never invented figures. */
export function FeatureRows({ features }: { features: Feature[] }) {
  return (
    <div className="mt-10 divide-y divide-border border-y border-border">
      {features.map((f, i) => (
        <div key={f.title} className="grid items-start gap-6 py-8 md:grid-cols-2 md:gap-12 lg:py-10">
          <div className={cn(i % 2 === 1 && "md:order-2")}>
            <div className="flex items-center gap-3">
              <span className="flex size-9 items-center justify-center rounded-md bg-primary-subtle text-primary">
                <f.icon className="size-5" strokeWidth={1.75} aria-hidden />
              </span>
              <h3 className="text-lg font-semibold text-ink">{f.title}</h3>
            </div>
            <div className="mt-3 text-md text-ink-2">{f.body}</div>
          </div>
          {f.points && f.points.length > 0 && (
            <ul className={cn("rounded-lg border border-border bg-surface p-5 shadow-sm", i % 2 === 1 && "md:order-1")}>
              {f.points.map((p) => (
                <li key={p} className="flex gap-2 border-b border-border py-2.5 text-base text-ink-2 first:pt-0 last:border-0 last:pb-0">
                  <span aria-hidden className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" />
                  {p}
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </div>
  );
}

export function BulletList({ items }: { items: string[] }) {
  return (
    <ul className="mt-4 space-y-2.5">
      {items.map((t) => (
        <li key={t} className="flex gap-2 text-md text-ink-2">
          <span aria-hidden className="mt-2.5 size-1.5 shrink-0 rounded-full bg-primary" />
          {t}
        </li>
      ))}
    </ul>
  );
}
