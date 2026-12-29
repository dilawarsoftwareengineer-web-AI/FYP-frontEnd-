import Link from "next/link";
import { ArrowRight, BarChart3, FileCheck2, FileText, Gauge, KeyRound, Lock, ScrollText, ShieldCheck, Target, Trash2 } from "lucide-react";
import { BridgeLines } from "./_components/bridge-lines";
import { HeroPreview } from "./_components/hero-preview";
import { buttonClasses } from "@/components/ui/button";
import { CtaPair, FeatureRows, MSection, SectionHeading, Steps, type Feature } from "./_components/marketing";
import { FaqAccordion } from "./_components/faq-accordion";
import { FAQ_HOME } from "./_components/faq-data";

const STEPS = [
  { title: "Create a profile", body: "Businesses enter company details and year-wise financial records. Investors set sectors, stages and ticket size." },
  { title: "Submit documents for verification", body: "Businesses upload registration, tax and CNIC documents. OCR compares them with the profile to produce a Trust Score." },
  { title: "Review matches", body: "Investors receive ranked businesses with the reasons for each match. Matched parties can then message each other." },
];

const FEATURES: Feature[] = [
  {
    icon: FileCheck2,
    title: "Document verification",
    body: "Uploaded documents are read with OCR and checked against the profile. The result is a Trust Score from 0 to 100 and a badge. Verification is document-based only and is not confirmed with SECP or FBR records.",
    points: ["Registration certificate, tax certificate and owner CNIC", "PDF, JPG or PNG uploads", "Unreadable files are flagged for re-upload", "Administrator overrides are recorded with a reason"],
  },
  {
    icon: Target,
    title: "Explainable matching",
    body: "Recommendations combine text similarity between business descriptions and investor interests with stage and ticket-size fit. Each match lists the factors behind it.",
    points: ["Sector similarity", "Stage match", "Investment amount compatibility", "Business tier and Trust Score shown alongside"],
  },
  {
    icon: BarChart3,
    title: "Financial analytics",
    body: "Revenue, profit and burn charts are drawn from the year-wise records the business enters. Predictions are shown only when enough data exists; otherwise the platform says so.",
    points: ["Year-wise revenue, profit and expenses", "Ratios such as margin and growth", "Runway and health score when data allows", "Downloadable Fundability Diagnostic Report (PDF)"],
  },
];

const CAPABILITIES = [
  { icon: FileCheck2, label: "Document checks with OCR" },
  { icon: Gauge, label: "Trust Score 0 to 100" },
  { icon: Target, label: "Explainable matching" },
  { icon: Lock, label: "End-to-end encrypted chat" },
  { icon: FileText, label: "PDF diagnostic report" },
];

const WALKTHROUGHS = [
  {
    title: "For businesses",
    href: "/for-businesses",
    link: "Learn more for businesses",
    steps: [
      ["Build your profile", "Add your company, industry, location and the funding you need."],
      ["Add financial records", "Revenue, profit, expenses and cash for each year."],
      ["Verify your documents", "Upload registration, tax and CNIC documents and follow their review."],
      ["Meet investors", "See who your visibility allows and reply to introduction requests."],
    ],
  },
  {
    title: "For investors",
    href: "/for-investors",
    link: "Learn more for investors",
    steps: [
      ["Set your preferences", "Choose sectors, stages and your ticket range."],
      ["Review recommendations", "Each one says why it matches."],
      ["Compare and save", "Put businesses side by side using their reported figures."],
      ["Start a conversation", "Message a business once you are matched or it accepts your request."],
    ],
  },
];

const SECURITY = [
  { icon: Lock, title: "Encrypted storage", body: "Documents are encrypted at rest; messages are end-to-end encrypted." },
  { icon: KeyRound, title: "Role-based access", body: "Business, investor and admin roles see only what they are allowed to. Sessions use HttpOnly cookies." },
  { icon: ScrollText, title: "Audit logs", body: "Administrative actions such as verification overrides are recorded." },
  { icon: Trash2, title: "Data retention", body: "CNIC numbers are masked in lists, and you can request deletion of your account and documents." },
];

export default function HomePage() {
  return (
    <>
      <section aria-labelledby="hero-title" className="vb-hero relative overflow-hidden">
        <BridgeLines />
        <div className="relative mx-auto max-w-(--container-content) px-4 pt-12 sm:px-6 lg:px-8 lg:pt-20">
          <div className="grid items-center gap-10 pb-12 lg:grid-cols-[1.15fr_1fr] lg:pb-16">
            <div className="vb-rise">
              <h1 id="hero-title" className="max-w-[13em] text-[2.25rem] font-extrabold leading-[1.12] tracking-tight text-white md:text-[3.5rem] xl:text-[4rem]">
                Where promising businesses meet the right investors.
              </h1>
              <p className="mt-6 max-w-xl text-md text-navy-text sm:text-lg sm:leading-8">
                Discover emerging businesses across Pakistan, review their credentials and connect through personalized recommendations.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <Link href="/explore" className={buttonClasses("primary", "lg", "h-12 bg-highlight px-7 text-navy hover:bg-highlight/90 active:bg-highlight/80 focus-visible:outline-white")}>
                  Explore Businesses
                  <ArrowRight aria-hidden />
                </Link>
                <Link href="/register?role=business" className={buttonClasses("secondary", "lg", "h-12 border-white/35 bg-transparent px-7 text-white hover:bg-white/10 active:bg-white/15 focus-visible:outline-white")}>
                  Raise Funding
                </Link>
              </div>
              <p className="mt-5 text-sm text-navy-label">VentureBridge does not guarantee funding or returns.</p>
            </div>
            <HeroPreview />
          </div>
          <ul className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4 border-t border-white/15 py-6 text-sm font-semibold text-navy-text lg:justify-between" aria-label="Platform capabilities">
            {CAPABILITIES.map(({ icon: Icon, label }) => (
              <li key={label} className="flex items-center gap-2.5">
                <Icon className="size-5 text-highlight" strokeWidth={1.75} aria-hidden />
                {label}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <MSection tone="page" labelledBy="how-title">
        <SectionHeading id="how-title" eyebrow="How it works" title="Three steps from profile to match" />
        <Steps steps={STEPS} cols={3} />
        <Link href="/how-it-works" className={buttonClasses("link", "md", "mt-8")}>
          Read the full process
        </Link>
      </MSection>

      <MSection tone="surface" labelledBy="features-title">
        <SectionHeading id="features-title" eyebrow="Platform" title="Built around verified information" />
        <FeatureRows features={FEATURES} />
      </MSection>

      <MSection tone="page" labelledBy="audience-title">
        <h2 id="audience-title" className="text-xl font-bold tracking-tight text-ink sm:text-2xl">Your path, step by step</h2>
        <div className="mt-8 grid gap-6 md:grid-cols-2">
          {WALKTHROUGHS.map((w) => (
            <div key={w.title} className="flex flex-col rounded-lg border border-border bg-surface p-6 sm:p-8">
              <h3 className="text-lg font-semibold text-ink">{w.title}</h3>
              <ol className="mt-4 space-y-4">
                {w.steps.map(([title, body], i) => (
                  <li key={title} className="flex gap-3">
                    <span aria-hidden className="tabular flex size-7 shrink-0 items-center justify-center rounded-full bg-primary-subtle text-sm font-semibold text-primary">{i + 1}</span>
                    <span>
                      <span className="block text-base font-semibold text-ink">{title}</span>
                      <span className="block text-base text-ink-2">{body}</span>
                    </span>
                  </li>
                ))}
              </ol>
              <div className="mt-auto pt-6">
                <Link href={w.href} className={buttonClasses("secondary", "md")}>{w.link}</Link>
              </div>
            </div>
          ))}
        </div>
      </MSection>

      <MSection tone="surface" labelledBy="security-title">
        <div className="flex items-center gap-2">
          <ShieldCheck className="size-5 text-primary" strokeWidth={1.75} aria-hidden />
          <h2 id="security-title" className="text-xl font-semibold tracking-tight text-ink sm:text-2xl">
            Security and privacy
          </h2>
        </div>
        <ul className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {SECURITY.map((s) => (
            <li key={s.title}>
              <s.icon className="size-5 text-ink-2" strokeWidth={1.75} aria-hidden />
              <h3 className="mt-3 text-md font-semibold text-ink">{s.title}</h3>
              <p className="mt-1 text-base text-ink-2">{s.body}</p>
            </li>
          ))}
        </ul>
      </MSection>

      <MSection tone="page" labelledBy="faq-title">
        <div className="grid gap-10 lg:grid-cols-[2fr_1fr] lg:gap-16">
          <div>
            <h2 id="faq-title" className="text-xl font-semibold tracking-tight text-ink sm:text-2xl">
              Frequently asked questions
            </h2>
            <div className="mt-6">
              <FaqAccordion items={FAQ_HOME} />
            </div>
            <Link href="/faq" className={buttonClasses("link", "md", "mt-4")}>
              All questions
            </Link>
          </div>
          <aside className="h-fit rounded-lg border border-border bg-surface p-6" aria-labelledby="questions-title">
            <h3 id="questions-title" className="text-md font-semibold text-ink">Questions?</h3>
            <p className="mt-1 text-base text-ink-2">For account, verification or data-deletion requests, contact the platform operator.</p>
            <Link href="/contact" className={buttonClasses("secondary", "md", "mt-4")}>
              Contact us
            </Link>
          </aside>
        </div>
      </MSection>

      <section aria-labelledby="start-title" className="vb-deep">
        <div className="mx-auto max-w-(--container-content) px-4 py-16 text-center sm:px-6 lg:py-24">
          <h2 id="start-title" className="text-2xl font-extrabold tracking-tight text-white lg:text-3xl">Start with verified information</h2>
          <p className="mx-auto mt-4 max-w-xl text-md text-white/80">Create a free account as a business looking for investment, or as an investor looking for opportunities.</p>
          <CtaPair
            className="mt-8 justify-center [&>a]:focus-visible:outline-white"
            primary={{ href: "/register?role=business", label: "Register your business" }}
            secondary={{ href: "/register?role=investor", label: "Register as investor" }}
          />
        </div>
      </section>
    </>
  );
}
