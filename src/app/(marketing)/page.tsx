import Link from "next/link";
import { BarChart3, FileCheck2, Lock, MessageSquare, Target } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";

const WORKFLOW = [
  ["Create a profile", "Businesses enter company details and year-wise financial records. Investors set sectors, stages and ticket size."],
  ["Verify documents", "Businesses upload registration, tax and CNIC documents. OCR extracts text and compares it with the profile to produce a Trust Score."],
  ["Get matched", "Investors receive a ranked list of businesses based on sector similarity, stage and investment amount compatibility."],
  ["Talk securely", "Matched parties exchange messages in real time. Messages are encrypted at rest."],
];

const FEATURES = [
  { icon: FileCheck2, title: "Document verification", body: "Uploaded documents are read with OCR and checked against the profile. The result is a Trust Score and a badge. Verification is document-based only and is not confirmed with SECP or FBR records." },
  { icon: Target, title: "Preference matching", body: "Recommendations combine text similarity between business descriptions and investor interests with stage and ticket-size fit. Each match lists the factors behind it." },
  { icon: BarChart3, title: "Financial analytics", body: "Revenue, profit and burn charts are drawn from the financial records the business enters. Predictions are shown only when enough data exists; otherwise the platform says so." },
  { icon: Lock, title: "Security and privacy", body: "Passwords are hashed, sessions use HttpOnly cookies, documents are encrypted at rest, and CNIC numbers are masked in lists and never sent to the AI assistant." },
];

const FAQ = [
  ["Does VentureBridge guarantee funding?", "No. VentureBridge helps businesses and investors find each other. Investment decisions remain with the parties."],
  ["Is verification confirmed with government records?", "No. Verification is based on OCR of uploaded documents compared with profile data. It is not an official government check."],
  ["Are AI assistant answers financial advice?", "No. Assistant answers are informational only."],
];

export default function HomePage() {
  return (
    <div>
      <section className="border-b border-border bg-surface">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-24">
          <div className="max-w-3xl">
            <h1 className="text-3xl font-semibold tracking-tight text-ink sm:text-4xl lg:text-5xl">
              Investment discovery for Pakistani businesses and investors
            </h1>
            <p className="mt-5 text-lg text-muted">
              VentureBridge brings verified business profiles, structured financial records and preference-based matching into one
              platform, so investors can evaluate opportunities and businesses can reach the right investors.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/register" className={buttonClasses("primary", "lg")}>Register as a business</Link>
              <Link href="/register" className={buttonClasses("secondary", "lg")}>Register as an investor</Link>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-semibold">How the platform works</h2>
        <ol className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {WORKFLOW.map(([t, b], i) => (
            <li key={t} className="border-t-2 border-navy pt-4">
              <p className="tabular text-sm font-medium text-muted">Step {i + 1}</p>
              <h3 className="mt-1 font-semibold">{t}</h3>
              <p className="mt-2 text-sm text-muted">{b}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y border-border bg-surface">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-16 sm:px-6 md:grid-cols-2">
          {FEATURES.map((f) => (
            <div key={f.title} className="flex gap-4">
              <f.icon className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden />
              <div>
                <h3 className="font-semibold">{f.title}</h3>
                <p className="mt-1 text-sm text-muted">{f.body}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <h2 className="text-2xl font-semibold">Frequently asked questions</h2>
        <dl className="mt-6 divide-y divide-border border-y border-border">
          {FAQ.map(([q, a]) => (
            <div key={q} className="py-4">
              <dt className="font-medium">{q}</dt>
              <dd className="mt-1 text-sm text-muted">{a}</dd>
            </div>
          ))}
        </dl>
        <Link href="/faq" className="mt-4 inline-block text-sm text-primary hover:underline">All questions</Link>
      </section>

      <section className="bg-navy">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-4 py-12 sm:px-6 md:flex-row md:items-center">
          <div>
            <h2 className="text-xl font-semibold text-white">Start with a complete profile</h2>
            <p className="mt-1 text-sm text-white/70">Registration takes a few minutes. <MessageSquare className="inline h-4 w-4" aria-hidden /> Messaging opens once you are matched.</p>
          </div>
          <Link href="/register" className={buttonClasses("primary", "lg")}>Create account</Link>
        </div>
      </section>
    </div>
  );
}
