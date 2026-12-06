import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "For Businesses" };

export default function ForBusinessesPage() {
  return (
    <ContentPage
      eyebrow="For businesses"
      title="Present your business to investors with verified information"
      intro="Startups and established businesses build a structured profile, verify their documents and reach investors whose preferences match."
      sections={[
        { heading: "Structured profile and financial records", body: <p>Record revenue, profit margin, growth rate, customers, prior funding, monthly expenses and cash balance per year. Charts and analytics are generated from these records.</p> },
        { heading: "Document verification and Trust Score", body: <p>Upload your registration certificate, tax certificate and CNIC. Accepted formats are PDF, JPG and PNG. The resulting Trust Score and badge appear on your profile. Verification is based on your documents and is not an official government check.</p> },
        { heading: "Fundability Diagnostic Report", body: <p>Download a PDF report that compares your figures with sector benchmarks where available and lists prioritised improvements.</p> },
        { heading: "Discover investors", body: <p>Browse investors whose visibility settings allow verified businesses to see them, and respond to messages from matched investors.</p> },
      ]}
      cta={{ href: "/register", label: "Register as a business" }}
    />
  );
}
