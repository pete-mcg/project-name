import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  getCurrentIndexingRun,
  getDocumentCount,
  startIndexingRun,
  IndexingApiError,
  IndexingAlreadyRunningError,
} from "../indexing";

const runningRun = {
  id: "run-1",
  status: "running",
  total: 5,
  processed: 2,
  skipped: 0,
  failed: 0,
  startedAt: "2026-05-15T10:00:00Z",
  finishedAt: null,
  errorReason: null,
};

function jsonResponse(body: unknown, init?: ResponseInit) {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
    ...init,
  });
}

describe("indexing API client", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("getCurrentIndexingRun -> parses GET /api/indexing/runs/current", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(runningRun));
    await expect(getCurrentIndexingRun()).resolves.toEqual(runningRun);
    expect(fetch).toHaveBeenCalledWith("/api/indexing/runs/current");
  });

  it("backend has no run yet -> getCurrentIndexingRun returns null", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse({ detail: "no indexing runs yet" }, { status: 404 }),
    );
    await expect(getCurrentIndexingRun()).resolves.toBeNull();
  });

  it("getDocumentCount -> parses GET /api/indexing/documents/count", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse({ count: 7 }));
    await expect(getDocumentCount()).resolves.toEqual({ count: 7 });
    expect(fetch).toHaveBeenCalledWith("/api/indexing/documents/count");
  });

  it("startIndexingRun -> parses successful POST /api/indexing/runs", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(runningRun, { status: 201 }));
    await expect(startIndexingRun()).resolves.toEqual(runningRun);
    expect(fetch).toHaveBeenCalledWith("/api/indexing/runs", { method: "POST" });
  });

  it("startIndexingRun -> throws typed already-running error on 409", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse({ detail: "indexing already running", runId: "run-9" }, { status: 409 }),
    );
    const promise = startIndexingRun();
    await expect(promise).rejects.toMatchObject({
      name: "IndexingAlreadyRunningError",
      status: 409,
      detail: "indexing already running",
      runId: "run-9",
    });
    await promise.catch((err) => {
      expect(err).toBeInstanceOf(IndexingAlreadyRunningError);
    });
  });

  it("non-409 failures -> throw typed API error with useful detail", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse({ detail: "boom" }, { status: 500 }));
    const promise = startIndexingRun();
    await expect(promise).rejects.toBeInstanceOf(IndexingApiError);
    await expect(promise).rejects.toThrow(/boom/);
  });

  it("invalid response payloads -> are rejected by Zod", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse({ count: "bad" }));
    await expect(getDocumentCount()).rejects.toThrow();
  });
});
