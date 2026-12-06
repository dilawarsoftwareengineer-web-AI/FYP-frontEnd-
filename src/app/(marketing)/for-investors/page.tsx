import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "For Investors" };

export default function ForInvestorsPage() {
  return (
    <ContentPage
      eyebrow="For investors"
      title="Find businesses that fit your investment criteria"
      intro="Set your sectors, stages and ticket size once. VentureBridge ranks businesses against those preferences and shows why each one was recommended."
      sections={[
        { heading: "Recommendations with explanations", body: <p>Each recommendation shows sector similarity, stage match and amount compatibility, together with the business tier and Trust Score.</p> },
        { heading: "Search, filter and compare", body: <p>Filter by sector, tier, verification status, revenue range and growth, and compare businesses side by side using their reported figures.</p> },
        { heading: "Analytics", body: <p>View revenue, profit and burn charts and model outputs such as success probability and runway. When there is not enough data, the platform shows &quot;Insufficient data&quot; rather than an estimate.</p> },
        { heading: "Privacy controls", body: <p>Choose whether your profile is visible publicly, to verified businesses only, or kept private.</p> },
      ]}
      cta={{ href: "/register", label: "Register as an investor" }}
    />
  );
}
