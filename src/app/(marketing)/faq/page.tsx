import { ContentPage } from "@/components/layout/content-page";

export const metadata = { title: "FAQ" };

const QA: [string, string][] = [
  ["Who can register?", "Businesses seeking investment and investors. Administrator accounts are created by the platform operator."],
  ["Which documents are needed for verification?", "A business registration certificate, a tax certificate and the owner CNIC, as PDF, JPG or PNG files."],
  ["How is the Trust Score calculated?", "Text extracted by OCR is compared with your profile and a set of validation rules is applied. The score ranges from 0 to 100 and determines the badge."],
  ["What if my document cannot be read?", "It is marked unreadable and you are asked to upload a clearer copy."],
  ["Who can message me?", "Only matched parties can open a conversation."],
  ["Are reviews published immediately?", "No. Reviews are moderated by an administrator before they appear."],
  ["Is the AI assistant financial advice?", "No. Answers are informational. CNIC numbers, documents and other users' private data are never sent to the assistant provider."],
  ["Can I delete my data?", "Contact the platform operator to request deletion of your account and documents."],
];

export default function FaqPage() {
  return (
    <ContentPage
      eyebrow="Help"
      title="Frequently asked questions"
      intro="Answers to common questions about accounts, verification, matching and privacy."
      sections={QA.map(([q, a]) => ({ heading: q, body: <p>{a}</p> }))}
    />
  );
}
