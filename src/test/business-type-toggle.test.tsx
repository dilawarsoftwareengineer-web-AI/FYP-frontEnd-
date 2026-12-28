import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BusinessAnalytics } from "@/app/(platform)/dashboard/analytics/business-analytics";
import { AnalyticsPanel } from "@/components/business/analytics-panel";

// M02-FE03 / FR-2.3: a startup sees burn rate and runway; an established business does not.
const api = vi.hoisted(() => ({ analytics: vi.fn(), chart: vi.fn(), predictions: vi.fn() }));
vi.mock("@/lib/api/endpoints", () => ({ businessApi: api }));
vi.mock("@/components/business/dual-model-assessment", () => ({ DualModelAssessment: () => null }));
vi.mock("@/components/business/v3-assessment", () => ({ V3AssessmentSection: () => null }));
vi.mock("@/components/charts/chart", () => ({ ChartPanel: () => null, SeriesChart: () => null, yearOnYear: () => undefined }));

const data = (business_type: "startup" | "established") => ({
  business_type, success_prob: 0.4, risk: "medium", expected_roi: 12, health_score: 60,
  runway: 3, runway_warning: true, runway_warning_months: 6, burn_rate: 50000,
});

const show = (node: React.ReactNode) =>
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>{node}</QueryClientProvider>);

beforeEach(() => {
  api.analytics.mockReset();
  api.chart.mockReset().mockResolvedValue({ labels: [], datasets: [] });
  api.predictions.mockReset().mockResolvedValue({ items: [] });
});

describe.each([
  ["business analytics page", () => <BusinessAnalytics businessId={1} />],
  ["analytics panel", () => <AnalyticsPanel businessId={1} />],
])("%s", (_name, component) => {
  it("shows runway, the warning and the burn charts to a startup", async () => {
    api.analytics.mockResolvedValue(data("startup"));
    show(component());
    expect(await screen.findByRole("alert")).toHaveTextContent(/6-month warning level/);
    expect(screen.getByText("Runway")).toBeInTheDocument();
    await waitFor(() => expect(api.chart).toHaveBeenCalledWith(1, "burn"));
  });

  it("shows none of them to an established business", async () => {
    api.analytics.mockResolvedValue(data("established"));
    show(component());
    expect(await screen.findByText("Health score")).toBeInTheDocument();
    expect(screen.queryByText("Runway")).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(api.chart).not.toHaveBeenCalledWith(1, "burn");
  });
});
