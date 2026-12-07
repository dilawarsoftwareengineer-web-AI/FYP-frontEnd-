import { describe, expect, it } from "vitest";
import { batchSummary } from "./endpoints";
import { adaptRecommendation } from "./adapters";

describe("batchSummary", () => {
  it("reports successes only", () => {
    expect(batchSummary({ batch_id: "x", succeeded: [1, 2], failed: [] }, "alert")).toBe("2 alerts updated.");
  });
  it("lists failures with their messages", () => {
    expect(batchSummary({ batch_id: "x", succeeded: [1], failed: [{ id: 9, code: "not_found", message: "User not found" }] }, "account"))
      .toBe("1 account updated; 1 failed (#9: User not found)");
  });
});

describe("adaptRecommendation feedback", () => {
  it("keeps saved/dismissed and drops unknown values", () => {
    expect(adaptRecommendation({ business_id: 1, score: 0.5, feedback: "saved" }).feedback).toBe("saved");
    expect(adaptRecommendation({ business_id: 1, score: 0.5, feedback: "bogus" }).feedback).toBeNull();
  });
});
