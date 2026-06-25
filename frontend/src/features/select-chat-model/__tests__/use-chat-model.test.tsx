import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useChatModel } from "../model/use-chat-model";
import * as api from "@shared/api";

describe("useChatModel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("available and selected model on mount -> loads available and selected model on mount", async () => {
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: true,
      models: ["phi3:mini", "llama3:8b"],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });

    const { result } = renderHook(() => useChatModel());

    await waitFor(() =>
      expect(result.current.state).toEqual({
        status: "ready",
        available: ["phi3:mini", "llama3:8b"],
        selected: "phi3:mini",
        startCommand: "ollama serve",
      }),
    );
  });

  it("status response is unreachable -> becomes unreachable", async () => {
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: false,
      models: [],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });

    const { result } = renderHook(() => useChatModel());

    await waitFor(() =>
      expect(result.current.state).toEqual({ status: "unreachable", startCommand: "ollama serve" }),
    );
  });

  it("empty model -> list becomes no-models", async () => {
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: true,
      models: [],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });

    const { result } = renderHook(() => useChatModel());

    await waitFor(() =>
      expect(result.current.state).toEqual({ status: "no-models", startCommand: "ollama serve" }),
    );
  });

  it("updates selected model on success -> select updates selected model on success", async () => {
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: true,
      models: ["phi3:mini", "llama3:8b"],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });
    const updateSpy = vi.spyOn(api, "updateChatModel").mockResolvedValue({ name: "llama3:8b" });

    const { result } = renderHook(() => useChatModel());
    await waitFor(() => expect(result.current.state.status).toBe("ready"));
    await act(async () => {
      await result.current.select("llama3:8b");
    });

    expect(updateSpy).toHaveBeenCalledWith("llama3:8b");
    expect(result.current.state).toMatchObject({ status: "ready", selected: "llama3:8b" });
  });

  it("error keeps selected unchanged and returns the error -> select error keeps selected unchanged and returns the error", async () => {
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: true,
      models: ["phi3:mini"],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });
    vi.spyOn(api, "updateChatModel").mockRejectedValue(
      new api.ChatModelApiError(400, "Model name cannot be empty.", "invalid_model_name"),
    );

    const { result } = renderHook(() => useChatModel());
    await waitFor(() => expect(result.current.state.status).toBe("ready"));
    let error: Error | null = null;
    await act(async () => {
      error = await result.current.select("bad");
    });

    expect(error).toBeInstanceOf(api.ChatModelApiError);
    expect(result.current.state).toMatchObject({ status: "ready", selected: "phi3:mini" });
  });
});
