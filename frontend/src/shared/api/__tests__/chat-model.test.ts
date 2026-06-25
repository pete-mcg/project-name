import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ChatModelApiError,
  getAvailableChatModels,
  getChatModel,
  updateChatModel,
} from "../chat-model";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("chat model client", () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("returns selected chat model on 200 -> get returns selected chat model on 200", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(200, { name: "phi3:mini" }));

    await expect(getChatModel()).resolves.toEqual({ name: "phi3:mini" });
    expect(fetchMock).toHaveBeenCalledWith("/api/settings/chat-model");
  });

  it("PUT -> returns selected chat model on 200 and posts JSON body", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(200, { name: "llama3:8b" }));

    await expect(updateChatModel("llama3:8b")).resolves.toEqual({ name: "llama3:8b" });
    expect(fetchMock).toHaveBeenCalledWith("/api/settings/chat-model", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "llama3:8b" }),
    });
  });

  it("PUT 400 structured detail -> throws ChatModelApiError with code", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(400, {
        detail: { code: "invalid_model_name", message: "Model name cannot be empty." },
      }),
    );

    const err = await updateChatModel("").catch((e) => e);

    expect(err).toBeInstanceOf(ChatModelApiError);
    expect(err.status).toBe(400);
    expect(err.code).toBe("invalid_model_name");
    expect(err.detail).toBe("Model name cannot be empty.");
  });

  it("available returns reachable model list -> get available returns reachable model list", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, {
        reachable: true,
        models: ["phi3:mini", "llama3:8b"],
        startCommand: "ollama serve",
      }),
    );

    await expect(getAvailableChatModels()).resolves.toEqual({
      reachable: true,
      models: ["phi3:mini", "llama3:8b"],
      startCommand: "ollama serve",
    });
    expect(fetchMock).toHaveBeenCalledWith("/api/settings/chat-model/available");
  });

  it("available parses unreachable empty list -> get available parses unreachable empty list", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(200, { reachable: false, models: [], startCommand: "ollama serve" }),
    );

    await expect(getAvailableChatModels()).resolves.toEqual({
      reachable: false,
      models: [],
      startCommand: "ollama serve",
    });
  });

  it("on bad response shape -> throws on bad response shape", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(200, { selected: "phi3:mini" }));

    await expect(getChatModel()).rejects.toThrow();
  });
});
