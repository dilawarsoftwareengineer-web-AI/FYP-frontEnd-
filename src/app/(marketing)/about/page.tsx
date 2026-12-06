import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "About" };

export default function AboutPage() {
  return (
    <ContentPage
      eyebrow="About"
      title="About VentureBridge"
      intro="VentureBridge is a final year project that explores how document verification, preference matching and financial analytics can make early-stage investment discovery in Pakistan more transparent."
      sections={[
        { heading: "Why it exists", body: <p>Startup directories list companies but rarely help investors judge credibility or fit. VentureBridge adds document-based verification, ranked recommendations and analytics drawn from reported financial records.</p> },
        { heading: "What it does not do", body: <ul className="list-disc space-y-1 pl-5"><li>It does not process payments or transfer funds.</li><li>It does not verify documents against SECP or FBR records.</li><li>It does not guarantee funding or investment returns.</li><li>It does not provide financial advice.</li></ul> },
      ]}
    />
  );
}
