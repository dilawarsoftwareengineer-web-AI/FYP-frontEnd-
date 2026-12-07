import type { QA } from "./faq-accordion";

export const FAQ_GENERAL: QA[] = [
  ["Does VentureBridge guarantee funding?", "No. VentureBridge helps businesses and investors find each other. Investment decisions remain with the parties."],
  ["Who can register?", "Businesses seeking investment and investors. Administrator accounts are created by the platform operator."],
  ["Is the AI assistant financial advice?", "No. Answers are informational. CNIC numbers, documents and other users' private data are never sent to the assistant provider."],
  ["Can I delete my data?", "Contact the platform operator to request deletion of your account and documents."],
];

export const FAQ_BUSINESS: QA[] = [
  ["Which documents are needed for verification?", "A business registration certificate, a tax certificate and the owner CNIC, as PDF, JPG or PNG files."],
  ["How is the Trust Score calculated?", "Text extracted by OCR is compared with your profile and a set of validation rules is applied. The score ranges from 0 to 100 and determines the badge."],
  ["Is verification confirmed with government records?", "No. Verification is based on OCR of uploaded documents compared with profile data. It is not an official government check."],
  ["What if my document cannot be read?", "It is marked unreadable and you are asked to upload a clearer copy."],
  ["Are reviews published immediately?", "No. Reviews are moderated by an administrator before they appear."],
];

export const FAQ_INVESTOR: QA[] = [
  ["How are recommendations ranked?", "They combine text similarity between business descriptions and your interests with stage match and ticket-size compatibility. Each match lists the contributing factors."],
  ["Who can message me?", "Only matched parties can open a conversation."],
  ["What happens when a business has little financial data?", "Charts and predictions are shown only when enough records exist; otherwise the platform shows \"Insufficient data\" instead of an estimate."],
];

/** Six items for the homepage accordion. */
export const FAQ_HOME: QA[] = [
  FAQ_GENERAL[0],
  FAQ_BUSINESS[2],
  FAQ_BUSINESS[1],
  FAQ_INVESTOR[0],
  FAQ_GENERAL[2],
  FAQ_INVESTOR[1],
];
