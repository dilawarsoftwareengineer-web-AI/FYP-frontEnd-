import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "Privacy Policy" };

export default function PrivacyPage() {
  return (
    <ContentPage
      eyebrow="Legal"
      title="Privacy Policy"
      intro="This policy describes what VentureBridge collects and how it is protected."
      sections={[
        { heading: "Information we collect", body: <p>Account email and role; business profile and financial records; investor preferences and optional portfolio entries; verification documents; messages; reviews; and security logs.</p> },
        { heading: "How documents and CNIC are protected", body: <p>Documents are stored encrypted at rest and are accessible only to the owner and administrators. Administrator access is logged. CNIC numbers are masked in lists and are never sent to the AI assistant provider.</p> },
        { heading: "Messages", body: <p>Messages are encrypted in your browser and can be read only by the two people in the conversation. Your chat passphrase is never sent to us, so we cannot recover it.</p> },
        { heading: "AI assistant", body: <p>Questions you send to the assistant are forwarded to an external language model provider after private data is removed.</p> },
        { heading: "Retention and deletion", body: <p>You may request deletion of your account and documents through the contact page. Audit logs required for security are retained.</p> },
      ]}
    />
  );
}
