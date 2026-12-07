import Link from "next/link";
import { buttonClasses } from "@/components/ui/button";
import { CtaPair, MSection, PageIntro, SectionHeading, Steps } from "../_components/marketing";

export const metadata = { title: "How It Works" };

export default function HowItWorksPage() {
  return (
    <>
      <PageIntro
        eyebrow="Platform"
        title="How VentureBridge works"
        intro="The platform has three roles: businesses seeking investment, investors looking for opportunities, and administrators who oversee verification and moderation."
      />

      <MSection tone="page" labelledBy="process">
        <SectionHeading id="process" title="The process" />
        <Steps
          cols={5}
          steps={[
            { title: "Registration and profiles", body: "Users register with an email, password and role. Businesses add company details and year-wise financial records. Every profile change is saved as a version." },
            { title: "Document verification", body: "Businesses upload a registration certificate, tax certificate and the owner CNIC for OCR checks." },
            { title: "Ranking and recommendations", body: "Verified businesses are placed in tiers; investors receive ranked recommendations." },
            { title: "Analytics", body: "Charts and model outputs are drawn from entered records when enough data exists." },
            { title: "Messaging and reviews", body: "Matched parties exchange real-time messages. Reviews are published after moderation." },
          ]}
        />
      </MSection>

      <MSection tone="surface" labelledBy="explained">
        <div className="grid gap-10 md:grid-cols-2 md:gap-16">
          <section aria-labelledby="verification-explained">
            <h2 id="verification-explained" className="text-xl font-semibold text-ink">How verification works</h2>
            <div className="mt-3 space-y-3 text-md text-ink-2">
              <p>The OCR pipeline extracts text from each uploaded document, compares it with the profile and applies validation rules. The outcome is a Trust Score from 0 to 100 and a badge.</p>
              <p>Unreadable documents are flagged for re-upload. Administrators can review and override results with a recorded reason. Verification is not confirmed with SECP or FBR records.</p>
            </div>
          </section>
          <section aria-labelledby="matching-explained">
            <h2 id="matching-explained" className="text-xl font-semibold text-ink">How matching works</h2>
            <div className="mt-3 space-y-3 text-md text-ink-2">
              <p>Verified businesses are placed in tiers using their financial records and Trust Score. Recommendations combine sector similarity, stage match and ticket-size compatibility.</p>
              <p>The contributing factors are shown for each match. Success probability, risk category, expected ROI, health score and runway appear only when enough data exists.</p>
            </div>
          </section>
        </div>
      </MSection>

      <MSection tone="page" labelledBy="next">
        <h2 id="next" className="text-xl font-semibold text-ink">Ready to start?</h2>
        <p className="mt-2 text-md text-ink-2">
          Still have questions?{" "}
          <Link href="/faq" className={buttonClasses("link", "md", "h-auto p-0 align-baseline")}>Read the FAQ</Link>
        </p>
        <CtaPair className="mt-6" primary={{ href: "/register", label: "Create account" }} secondary={{ href: "/login", label: "Log in" }} />
      </MSection>
    </>
  );
}
