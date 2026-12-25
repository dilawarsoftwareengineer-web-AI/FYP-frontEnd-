import Link from "next/link";
import { ArrowRight, BarChart3, FileCheck2, FileText, Gauge, KeyRound, Lock, ScrollText, ShieldCheck, Target, Trash2 } from "lucide-react";
import { Orbit } from "@/components/brand/orbit";
import { buttonClasses } from "@/components/ui/button";
import { BulletList, CtaPair, FeatureRows, MSection, SectionHeading, Steps, type Feature } from "./_components/marketing";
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

const SECURITY = [
  { icon: Lock, title: "Encrypted storage", body: "Documents are encrypted at rest; messages are end-to-end encrypted." },
  { icon: KeyRound, title: "Role-based access", body: "Business, investor and admin roles see only what they are allowed to. Sessions use HttpOnly cookies." },
  { icon: ScrollText, title: "Audit logs", body: "Administrative actions such as verification overrides are recorded." },
  { icon: Trash2, title: "Data retention", body: "CNIC numbers are masked in lists, and you can request deletion of your account and documents." },
];

export default function HomePage() {
  return (
    <>
      <section aria-labelledby="hero-title" className="vb-hero -mt-[65px] overflow-hidden lg:-mt-[73px]">
        <div className="mx-auto max-w-(--container-content) px-4 pt-24 sm:px-6 md:pt-[120px] lg:px-8 lg:pt-[152px]">
          <div className="grid items-start gap-12 pb-14 lg:grid-cols-[1.08fr_1fr] lg:gap-8 lg:pb-20">
            <div className="vb-rise">
              <h1 id="hero-title" className="text-[2rem] leading-[2.5rem] min-[375px]:text-[2.25rem] min-[375px]:leading-[2.875rem] font-extrabold tracking-tight md:text-[3.5rem] md:leading-[3.875rem] lg:text-[3.25rem] lg:leading-[4.375rem] xl:text-[3.5rem] xl:leading-[4.25rem]">
                <span className="block max-w-[11.5em] text-navy">Where Ambitious Businesses</span>{" "}
                <span className="block max-w-[13em] text-white">Meet Their Next Investment Opportunity.</span>
              </h1>
              <p className="mt-6 max-w-xl text-md text-white/90 sm:text-lg sm:leading-8">
                Discover verified businesses, intelligent investment opportunities and data-driven connections through one unified investment platform.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
                <Link href="/explore" className={buttonClasses("primary", "lg", "h-13 bg-navy px-7 shadow-[0_14px_34px_rgb(16_19_35/0.45)] hover:-translate-y-0.5 hover:bg-navy-hover active:bg-navy-active focus-visible:outline-white")}>
                  Explore Opportunities
                  <ArrowRight aria-hidden />
                </Link>
                <Link href="/register" className={buttonClasses("secondary", "lg", "h-13 border-white/40 bg-white/10 px-7 text-white backdrop-blur-sm hover:bg-white/20 active:bg-white/25 focus-visible:outline-white")}>
                  Join Venture Bridge
                </Link>
              </div>
              <p className="mt-5 text-sm text-white/75">VentureBridge does not guarantee funding or returns.</p>
            </div>
            <Orbit className="max-w-[min(100%,540px)] lg:-mt-12" />
          </div>
          <ul className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4 border-t border-white/15 py-7 text-sm font-semibold text-white/80 lg:justify-between" aria-label="Platform capabilities">
            {CAPABILITIES.map(({ icon: Icon, label }) => (
              <li key={label} className="flex items-center gap-2.5">
                <Icon className="size-5" strokeWidth={1.75} aria-hidden />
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
        <h2 id="audience-title" className="sr-only">Who it is for</h2>
        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-lg border border-border bg-surface p-6 sm:p-8">
            <h3 className="text-lg font-semibold text-ink">For businesses</h3>
            <BulletList
              items={[
                "Record year-wise revenue, profit, expenses and cash balance",
                "Verify registration, tax and CNIC documents",
                "Download a Fundability Diagnostic Report",
                "Discover investors whose visibility allows it",
              ]}
            />
            <Link href="/for-businesses" className={buttonClasses("secondary", "md", "mt-6")}>
              Learn more for businesses
            </Link>
          </div>
          <div className="rounded-lg border border-border bg-surface p-6 sm:p-8">
            <h3 className="text-lg font-semibold text-ink">For investors</h3>
            <BulletList
              items={[
                "Set sectors, stages and ticket size once",
                "Get ranked recommendations with reasons",
                "Filter and compare businesses side by side",
                "Control who can see your profile",
              ]}
            />
            <Link href="/for-investors" className={buttonClasses("secondary", "md", "mt-6")}>
              Learn more for investors
            </Link>
          </div>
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
