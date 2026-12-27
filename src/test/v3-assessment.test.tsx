import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { V3AssessmentSection } from "@/components/business/v3-assessment";

const m = vi.hoisted(() => ({ get: vi.fn(), list: vi.fn(), upload: vi.fn() }));
vi.mock("@/lib/api/endpoints", () => ({ businessApi: { v3Assessment: m.get, v3Assessments: m.list, v3Upload: m.upload } }));

const result = {
  id: 1,
  computed_at: "2026-12-27T00:00:00Z",
  business_credibility: {
    anomaly: { status: "not_assessed", reason: "Not enough figures.", missing: [] },
    regulatory: "",
    fraud: "Not assessed: there are no confirmed fraud cases to learn from.",
    declared_vs_statement: { to_check: [] },
  },
  funding_potential: { status: "not_trainable", explanation: "No funding probability is given." },
  document_reliability: { status: "not_assessed", summary: "No readable statement has been provided.", statement: null },
  overall: {
    category: "insufficient_evidence",
    label: "Insufficient evidence",
    explanation: "Not supported yet.",
    confidence: "low",
    strengths: [],
    risks: [],
    missing: ["Declared financial records."],
  },
  disclaimer: "Experimental decision support.",
};

const show = () =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <V3AssessmentSection businessId={1} latest={null} />
    </QueryClientProvider>,
  );

describe("V3 assessment", () => {
  it("shows the category and missing information without any score, and waits for a file", async () => {
    m.get.mockResolvedValue(result);
    m.list.mockResolvedValue({ items: [] });
    show();
    expect(await screen.findByText("Overall: Insufficient evidence")).toBeInTheDocument();
    expect(screen.getByText("Declared financial records.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Read statement" })).toBeDisabled();
    expect(document.body.textContent).not.toMatch(/%/);
  });
});
