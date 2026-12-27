import { describe, expect, it, vi } from "vitest";
import { onceCache } from "./once-cache";

describe("onceCache", () => {
  it("does the work once per key, even while it is still running", async () => {
    const once = onceCache<string>();
    const work = vi.fn(async () => "plain");
    await expect(Promise.all([once("a:1", work), once("a:1", work)])).resolves.toEqual(["plain", "plain"]);
    await once("a:1", work);
    expect(work).toHaveBeenCalledTimes(1);
    await once("b:1", work); // a new chat key decrypts again
    expect(work).toHaveBeenCalledTimes(2);
  });

  it("tries again after a failed result", async () => {
    const once = onceCache<string>();
    const work = vi.fn<() => Promise<string | null>>().mockResolvedValueOnce(null).mockResolvedValueOnce("plain");
    await expect(once("a:1", work)).resolves.toBeNull();
    await expect(once("a:1", work)).resolves.toBe("plain");
  });
});
