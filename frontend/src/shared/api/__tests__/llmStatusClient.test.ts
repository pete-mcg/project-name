import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { fetchLlmStatus, LlmStatusApiError } from "../llmStatus";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("llmStatus client", () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("parses reachable status", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, {
        reachable: true,
        models: ["phi3:mini", "all-minilm:22m"],
        start_command: "ollama serve",
        error: null,
      }),
    );
    const out = await fetchLlmStatus();
    expect(out.reachable).toBe(true);
    expect(out.models).toEqual(["phi3:mini", "all-minilm:22m"]);
    expect(out.start_command).toBe("ollama serve");
    expect(out.error).toBeNull();
    expect(fetchMock).toHaveBeenCalledWith("/api/llm/status");
  });

  it("parses unreachable status with start_command and error", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, {
        reachable: false,
        models: [],
        start_command: "ollama serve",
        error: "connect error: Name or service not known",
      }),
    );
    const out = await fetchLlmStatus();
    expect(out.reachable).toBe(false);
    expect(out.models).toEqual([]);
    expect(out.start_command).toBe("ollama serve");
    expect(out.error).toBe("connect error: Name or service not known");
  });

  it("throws LlmStatusApiError on non-200", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(500, { detail: "boom" }));
    const err = await fetchLlmStatus().catch((e) => e);
    expect(err).toBeInstanceOf(LlmStatusApiError);
    expect(err.status).toBe(500);
    expect(err.detail).toBe("boom");
  });
});
