import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchHealth } from "../health-client";

describe("fetchHealth", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("healthy response -> returns parsed status", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(Response.json({ status: "ok" }));

    await expect(fetchHealth()).resolves.toEqual({ status: "ok" });
    expect(fetchSpy).toHaveBeenCalledWith("/api/health");
  });

  it("unhealthy response -> throws status error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response(null, { status: 503 }));

    await expect(fetchHealth()).rejects.toThrow("health failed: 503");
  });
});
