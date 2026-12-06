import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "Terms of Use" };

export default function TermsPage() {
  return (
    <ContentPage
      eyebrow="Legal"
      title="Terms of Use"
      intro="By using VentureBridge you agree to these terms."
      sections={[
        { heading: "Accurate information", body: <p>You must provide accurate profile, financial and document information. Submitting forged documents may result in suspension.</p> },
        { heading: "No financial advice or guarantees", body: <p>VentureBridge does not provide financial advice, does not guarantee funding or returns, and does not process payments. Analytics and assistant answers are informational.</p> },
        { heading: "Verification limits", body: <p>Trust Scores and badges reflect automated checks of uploaded documents and are not confirmation from any government authority.</p> },
        { heading: "Conduct", body: <p>Harassment, spam and misleading reviews are not allowed. Administrators may moderate content and suspend accounts, with reasons recorded in the audit log.</p> },
      ]}
    />
  );
}
