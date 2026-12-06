import { VerificationDocument, DocumentType, VerificationStatus } from "@/types/domain";

export const mockDocuments: VerificationDocument[] = [
  {
    id: "doc-1",
    businessId: "biz-1",
    type: "registration" as DocumentType,
    fileName: "SECP_Certificate.pdf",
    fileSize: 245760,
    uploadedAt: new Date("2024-08-15"),
    status: "verified" as VerificationStatus,
    extractedData: {
      registrationNumber: "0123456",
      companyName: "AgriTech Solutions Pvt Ltd",
    },
  },
  {
    id: "doc-2",
    businessId: "biz-1",
    type: "tax" as DocumentType,
    fileName: "NTN_Certificate.pdf",
    fileSize: 163840,
    uploadedAt: new Date("2024-08-15"),
    status: "verified" as VerificationStatus,
    extractedData: {
      ntnNumber: "1234567-8",
    },
  },
  {
    id: "doc-3",
    businessId: "biz-1",
    type: "identity" as DocumentType,
    fileName: "CNIC_Front.jpg",
    fileSize: 327680,
    uploadedAt: new Date("2024-08-15"),
    status: "verified" as VerificationStatus,
    extractedData: {
      cnicNumber: "*****-*******-*",
    },
  },
];
