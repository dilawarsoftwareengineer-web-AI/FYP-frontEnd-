import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "How It Works" };

export default function HowItWorksPage() {
  return (
    <ContentPage
      eyebrow="Platform"
      title="How VentureBridge works"
      intro="The platform has three roles: businesses seeking investment, investors looking for opportunities, and administrators who oversee verification and moderation."
      sections={[
        { heading: "1. Registration and profiles", body: <p>Users register with an email, password and role. Businesses complete a profile (name, sector, year established, funding sought, business type) and add year-wise financial records. Every profile change is saved as a version.</p> },
        { heading: "2. Document verification", body: <p>Businesses upload a registration certificate, tax certificate and the owner CNIC. The OCR pipeline extracts text, compares it with the profile and applies validation rules. The outcome is a Trust Score from 0 to 100 and a badge. Unreadable documents are flagged for re-upload. Administrators can review and override results with a recorded reason.</p> },
        { heading: "3. Ranking and recommendations", body: <p>Verified businesses are placed in tiers using their financial records and Trust Score. Investors receive recommendations that combine sector similarity, stage match and ticket-size compatibility, with the contributing factors shown for each match.</p> },
        { heading: "4. Analytics", body: <p>Businesses and investors see revenue, profit and burn charts drawn from entered records, along with success probability, risk category, expected ROI, health score and runway when enough data exists. A Fundability Diagnostic Report can be downloaded as a PDF.</p> },
        { heading: "5. Messaging and reviews", body: <p>Matched investors and businesses exchange real-time messages. Investors can rate and review businesses; reviews are published after moderation.</p> },
      ]}
      cta={{ href: "/register", label: "Create account" }}
    />
  );
}
