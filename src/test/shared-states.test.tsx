import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { EmptyState, InlineAlert } from "@/components/shared/states";
import { Badge } from "@/components/ui/badge";

describe("shared status components", () => {
  it("alert exposes one alert role with its title, detail and action", () => {
    render(<InlineAlert title="Upload failed" action={<button>Retry</button>}>Try a smaller file.</InlineAlert>);
    const alerts = screen.getAllByRole("alert").filter((n) => n.textContent?.includes("Upload failed"));
    expect(alerts).toHaveLength(1);
    expect(screen.getByText("Try a smaller file.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("empty state has a heading and its action", () => {
    render(<EmptyState title="No documents yet" description="Upload one to start." action={<button>Upload</button>} />);
    expect(screen.getByRole("heading", { name: "No documents yet" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Upload" })).toBeInTheDocument();
  });

  it("status badge is readable as text in both forms", () => {
    render(<><Badge tone="warning">Pending</Badge><Badge tone="success" dot>Verified</Badge></>);
    expect(screen.getByText("Pending")).toBeInTheDocument();
    expect(screen.getByText("Verified")).toBeInTheDocument();
  });
});
