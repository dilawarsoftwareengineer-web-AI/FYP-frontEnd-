import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { textOf } from "@/lib/text-of";
import { Button } from "@/components/ui/button";

describe("textOf", () => {
  it("reads nested and mixed children", () => {
    expect(textOf(<span>More filters{" "}<b>(2)</b></span>)).toBe("More filters (2)");
    expect(textOf(null)).toBe("");
  });
  it("gives a button with mixed children its full accessible name", () => {
    render(<Button>More filters{" (2)"}</Button>);
    expect(screen.getByRole("button", { name: "More filters (2)" })).toBeInTheDocument();
  });
});
