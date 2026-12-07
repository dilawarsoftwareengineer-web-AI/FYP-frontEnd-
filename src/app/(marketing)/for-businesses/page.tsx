import { BarChart3, FileCheck2, FileText, Search } from "lucide-react";
import { CtaPair, FeatureRows, MSection, PageIntro, SectionHeading, Steps } from "../_components/marketing";

export const metadata = { title: "For Businesses" };

export default function ForBusinessesPage() {
  return (
    <>
      <PageIntro
        eyebrow="For businesses"
        title="Present your business to investors with verified information"
        intro="Startups and established businesses build a structured profile, verify their documents and reach investors whose preferences match."
      >
        <CtaPair primary={{ href: "/register?role=business", label: "Register your business" }} secondary={{ href: "/how-it-works", label: "How it works" }} />
      </PageIntro>

      <MSection tone="page" labelledBy="biz-features">
        <SectionHeading id="biz-features" title="What you get" />
        <FeatureRows
          features={[
            {
              icon: BarChart3,
              title: "Structured profile and financial records",
              body: "Record revenue, profit margin, growth rate, customers, prior funding, monthly expenses and cash balance per year. Charts and analytics are generated from these records.",
              points: ["Every profile change is saved as a version", "Charts drawn only from the records you enter"],
            },
            {
              icon: FileCheck2,
              title: "Document verification and Trust Score",
              body: "Upload your registration certificate, tax certificate and CNIC. The resulting Trust Score and badge appear on your profile. Verification is based on your documents and is not an official government check.",
              points: ["Accepted formats: PDF, JPG and PNG", "Unreadable files are flagged for re-upload"],
            },
            {
              icon: FileText,
              title: "Fundability Diagnostic Report",
              body: "Download a PDF report that compares your figures with sector benchmarks where available and lists prioritised improvements.",
            },
            {
              icon: Search,
              title: "Discover investors",
              body: "Browse investors whose visibility settings allow verified businesses to see them, and respond to messages from matched investors.",
            },
          ]}
        />
      </MSection>

      <MSection tone="surface" labelledBy="biz-steps">
        <SectionHeading id="biz-steps" title="Getting started" />
        <Steps
          steps={[
            { title: "Create an account", body: "Register with your email and choose the business role." },
            { title: "Complete your profile", body: "Add company details and year-wise financial records." },
            { title: "Upload documents", body: "Submit registration, tax and CNIC documents for verification." },
            { title: "Respond to investors", body: "Matched investors can message you; reply from your dashboard." },
          ]}
        />
        <CtaPair className="mt-10" primary={{ href: "/register?role=business", label: "Register your business" }} secondary={{ href: "/faq", label: "Read the FAQ" }} />
      </MSection>
    </>
  );
}
