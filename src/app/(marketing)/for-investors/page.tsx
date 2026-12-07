import { BarChart3, EyeOff, ListFilter, Target } from "lucide-react";
import { CtaPair, FeatureRows, MSection, PageIntro, SectionHeading, Steps } from "../_components/marketing";

export const metadata = { title: "For Investors" };

export default function ForInvestorsPage() {
  return (
    <>
      <PageIntro
        eyebrow="For investors"
        title="Find businesses that fit your investment criteria"
        intro="Set your sectors, stages and ticket size once. VentureBridge ranks businesses against those preferences and shows why each one was recommended."
      >
        <CtaPair primary={{ href: "/register?role=investor", label: "Register as investor" }} secondary={{ href: "/how-it-works", label: "How it works" }} />
      </PageIntro>

      <MSection tone="page" labelledBy="inv-features">
        <SectionHeading id="inv-features" title="What you get" />
        <FeatureRows
          features={[
            {
              icon: Target,
              title: "Recommendations with explanations",
              body: "Each recommendation shows sector similarity, stage match and amount compatibility, together with the business tier and Trust Score.",
              points: ["Sector similarity", "Stage match", "Investment amount compatibility"],
            },
            {
              icon: ListFilter,
              title: "Search, filter and compare",
              body: "Filter by sector, tier, verification status, revenue range and growth, and compare businesses side by side using their reported figures.",
            },
            {
              icon: BarChart3,
              title: "Analytics",
              body: "View revenue, profit and burn charts and model outputs such as success probability and runway. When there is not enough data, the platform shows \"Insufficient data\" rather than an estimate.",
            },
            {
              icon: EyeOff,
              title: "Privacy controls",
              body: "Choose whether your profile is visible publicly, to verified businesses only, or kept private.",
            },
          ]}
        />
      </MSection>

      <MSection tone="surface" labelledBy="inv-steps">
        <SectionHeading id="inv-steps" title="Getting started" />
        <Steps
          steps={[
            { title: "Create an account", body: "Register with your email and choose the investor role." },
            { title: "Set your preferences", body: "Sectors, stages, ticket size and profile visibility." },
            { title: "Review recommendations", body: "See ranked businesses and the reasons behind each match." },
            { title: "Compare and message", body: "Compare figures side by side and contact matched businesses." },
          ]}
        />
        <CtaPair className="mt-10" primary={{ href: "/register?role=investor", label: "Register as investor" }} secondary={{ href: "/faq", label: "Read the FAQ" }} />
      </MSection>
    </>
  );
}
