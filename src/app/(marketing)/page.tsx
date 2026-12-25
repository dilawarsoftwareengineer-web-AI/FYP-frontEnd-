import Link from "next/link";
import { BarChart3, FileCheck2, KeyRound, Lock, ScrollText, ShieldCheck, Target, Trash2 } from "lucide-react";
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

const SECURITY = [
  { icon: Lock, title: "Encrypted storage", body: "Documents are encrypted at rest; messages are end-to-end encrypted." },
  { icon: KeyRound, title: "Role-based access", body: "Business, investor and admin roles see only what they are allowed to. Sessions use HttpOnly cookies." },
  { icon: ScrollText, title: "Audit logs", body: "Administrative actions such as verification overrides are recorded." },
  { icon: Trash2, title: "Data retention", body: "CNIC numbers are masked in lists, and you can request deletion of your account and documents." },
];

export default function HomePage() {
  return (
    <>
      <MSection tone="surface" labelledBy="hero-title">
        <div className="grid items-center gap-10 lg:grid-cols-[1.1fr_1fr] lg:gap-16">
          <div>
            <h1 id="hero-title" className="text-[1.875rem] leading-[2.375rem] font-semibold tracking-tight text-ink lg:text-3xl">
              Investment discovery for Pakistani SMEs and investors
            </h1>
            <p className="mt-5 max-w-xl text-md text-ink-2 sm:text-lg sm:leading-8">
              Verified business profiles, year-wise financials and explainable matching in one place.
            </p>
            <CtaPair
              className="mt-8"
              primary={{ href: "/register?role=business", label: "Register your business" }}
              secondary={{ href: "/register?role=investor", label: "Register as investor" }}
            />
            <p className="mt-4 text-sm text-muted">VentureBridge does not guarantee funding or returns.</p>
          </div>
          <div className="rounded-lg border border-border bg-page p-5 shadow-md sm:p-6" aria-labelledby="hero-panel-title">
            <p id="hero-panel-title" className="text-sm font-semibold text-ink">What an investor sees for each match</p>
            <dl className="mt-4 divide-y divide-border rounded-md border border-border bg-surface text-base">
              {[
                ["Verification", "Trust Score and badge from document checks"],
                ["Tier", "Based on financial records and Trust Score"],
                ["Sector similarity", "Business description against your interests"],
                ["Stage and ticket size", "Compared with your stated preferences"],
                ["Analytics", "Charts from reported records, or \"Insufficient data\""],
              ].map(([k, v]) => (
                <div key={k} className="grid gap-1 px-4 py-3 sm:grid-cols-[10rem_1fr] sm:gap-4">
                  <dt className="font-medium text-ink">{k}</dt>
                  <dd className="text-ink-2">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </MSection>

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
    </>
  );
}
