import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { DecisionDialog } from "@/components/verification/decision-dialog";
import { VerificationLabels } from "@/components/verification/labels";

const labels = {
  documents_checked: { met: false, date: null, label: "Documents checked", meaning: "Uploaded documents are readable and consistent." },
  official_source: { items: [], label: "Confirmed against official source", meaning: "Only what a reviewer checked on SECP or FBR." },
  disclaimer: "Verification is not a guarantee that a business is legitimate or a recommendation to invest.",
};

describe("verification labels", () => {
  it("keeps the two statements apart and always shows the disclaimer", () => {
    render(<VerificationLabels labels={labels} />);
    expect(screen.getByText("Documents checked: not yet")).toBeInTheDocument();
    expect(screen.getByText("No SECP or FBR confirmation is recorded for the live result.")).toBeInTheDocument();
    expect(screen.getByText(/Authenticity detector unavailable/)).toBeInTheDocument();
    expect(screen.getByText(labels.disclaimer)).toBeInTheDocument();
  });
});

describe("decision dialog", () => {
  it("does not decide without a reason code and a note", () => {
    HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
      this.open = true;
    };
    const confirm = vi.fn();
    render(<DecisionDialog decision="reject" title="Reject" confirmLabel="Reject verification" onClose={vi.fn()} onConfirm={confirm} />);
    const button = screen.getByRole("button", { name: "Reject verification", hidden: true });
    fireEvent.click(button);
    expect(confirm).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("Reason code"), { target: { value: "details_mismatch" } });
    fireEvent.change(screen.getByLabelText("Note to the business"), { target: { value: "Names differ" } });
    fireEvent.click(button);
    expect(confirm).toHaveBeenCalledWith({ reason_code: "details_mismatch", reason: "Names differ", internal_note: undefined });
  });
});
