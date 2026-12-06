import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { ApiError } from "@/lib/api/client";
import { ErrorState, QueryState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { SeriesChart } from "@/components/charts/chart";

vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => (
    <a href={href} {...rest}>{children}</a>
  ),
}));

const q = <T,>(over: Partial<{ data: T; isPending: boolean; isError: boolean; error: unknown }>) => ({
  data: undefined as T | undefined,
  isPending: false,
  isError: false,
  error: null,
  refetch: vi.fn(),
  ...over,
});

describe("QueryState", () => {
  it("shows loading status", () => {
    render(<QueryState query={q({ isPending: true })}>{() => <p>done</p>}</QueryState>);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });
  it("shows empty state", () => {
    render(
      <QueryState query={q({ data: [] as number[] })} isEmpty={(d) => d.length === 0}>
        {() => <p>done</p>}
      </QueryState>,
    );
    expect(screen.getByText("Nothing here yet")).toBeInTheDocument();
  });
  it("renders children with data", () => {
    render(<QueryState query={q({ data: 5 })}>{(d) => <p>value {d}</p>}</QueryState>);
    expect(screen.getByText("value 5")).toBeInTheDocument();
  });
  it("error state retries", () => {
    const query = q({ isError: true, error: new ApiError({ status: 500, code: "x", message: "Boom", requestId: "r1" }) });
    render(<QueryState query={query}>{() => null}</QueryState>);
    expect(screen.getByText("Boom")).toBeInTheDocument();
    expect(screen.getByText("Reference: r1")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(query.refetch).toHaveBeenCalled();
  });
});

describe("ErrorState", () => {
  it("renders forbidden state for 403", () => {
    render(<ErrorState error={new ApiError({ status: 403, code: "forbidden", message: "Nope" })} />);
    expect(screen.getByText("Access restricted")).toBeInTheDocument();
  });
});

describe("UI primitives", () => {
  it("button shows busy state and disables while loading", () => {
    render(<Button loading>Save changes</Button>);
    const b = screen.getByRole("button", { name: "Save changes" });
    expect(b).toBeDisabled();
    expect(b).toHaveAttribute("aria-busy", "true");
  });
  it("input links its label and error", () => {
    render(<Input label="Email" error="Invalid" />);
    const input = screen.getByLabelText("Email");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Invalid");
  });
  it("chart shows insufficient data instead of an empty chart", () => {
    render(<SeriesChart title="Revenue" series={{ labels: [], datasets: [] }} />);
    expect(screen.getByText("Insufficient data")).toBeInTheDocument();
  });
});
