import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "Contact" };

export default function ContactPage() {
  const email = process.env.NEXT_PUBLIC_CONTACT_EMAIL;
  return (
    <ContentPage
      eyebrow="Contact"
      title="Contact the VentureBridge team"
      intro="For account, verification or data-deletion requests, contact the platform operator."
      sections={[
        {
          heading: "Email",
          body: email ? (
            <p>
              <a className="text-primary underline" href={`mailto:${email}`}>{email}</a>
            </p>
          ) : (
            <p>The contact address is configured by the deploying organisation (NEXT_PUBLIC_CONTACT_EMAIL) and is not set in this environment.</p>
          ),
        },
        { heading: "Signed-in users", body: <p>If you have an account, you can also use the AI assistant for navigation questions from your dashboard.</p> },
      ]}
    />
  );
}
