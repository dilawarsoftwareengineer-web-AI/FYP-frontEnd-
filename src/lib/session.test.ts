import { QueryClient, QueryObserver } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import type { CurrentUser } from "@/lib/api/types";
import { ME_KEY, switchIdentity } from "./session";

const user = (user_id: number, email: string, role: CurrentUser["role"] = "business") =>
  ({ user_id, email, role }) as CurrentUser;

const signedIn = (u: CurrentUser) => {
  const qc = new QueryClient();
  qc.setQueryData(ME_KEY, u);
  qc.setQueryData(["business", "me"], { name: "A Ltd" });
  return qc;
};

describe("switchIdentity", () => {
  it("drops the previous account's data between two users of the same role", () => {
    const qc = signedIn(user(1, "a@example.com"));
    switchIdentity(qc, user(2, "b@example.com"));
    expect(qc.getQueryData(["business", "me"])).toBeUndefined();
  });

  it("keeps the cache while the account is unchanged", () => {
    const qc = signedIn(user(1, "a@example.com"));
    switchIdentity(qc, user(1, "a@example.com"));
    expect(qc.getQueryData(["business", "me"])).toEqual({ name: "A Ltd" });
  });

  it("keeps identity subscribers attached through sign-out and the next sign-in", () => {
    const qc = signedIn(user(1, "a@example.com"));
    const seen: (string | undefined)[] = [];
    const observer = new QueryObserver<CurrentUser | null>(qc, { queryKey: ME_KEY, enabled: false });
    const stop = observer.subscribe((r) => seen.push(r.data?.email));
    for (const next of [null, user(2, "b@example.com", "investor")]) {
      switchIdentity(qc, next);
      qc.setQueryData(ME_KEY, next);
    }
    stop();
    expect(observer.getCurrentResult().data?.email).toBe("b@example.com");
  });
});
