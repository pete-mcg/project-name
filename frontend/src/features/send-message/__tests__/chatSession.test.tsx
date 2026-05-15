import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useChatSession } from "../model/chatSession";
import * as api from "@shared/api";

describe("useChatSession", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("AC-002-002-001: token events update assistant message progressively", async () => {
    let release!: () => void;
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Hel" } });
      await new Promise<void>((resolve) => {
        release = resolve;
      });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "lo" } });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      void result.current.submit("Where?");
    });

    await waitFor(() => expect(result.current.messages.at(-1)?.content).toBe("Hel"));
    await act(async () => release());
    await waitFor(() => expect(result.current.messages.at(-1)?.content).toBe("Hello"));
    expect(result.current.messages.at(-1)?.status).toBe("complete");
  });

  it("AC-002-002-003: mid-stream error keeps partial content and exposes inline error text", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Partial" } });
      handlers.onEvent({
        type: "error",
        payload: {
          code: "llm_stream_lost",
          message: "Local model stream was interrupted.",
          recoverable: true,
          hint: null,
        },
      });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Where?");
    });

    expect(result.current.messages.at(-1)).toMatchObject({
      role: "assistant",
      content: "Partial",
      status: "error",
      error: "Local model stream was interrupted.",
    });
  });

  it("passes in-memory history on second submit", async () => {
    const sendSpy = vi
      .spyOn(api, "sendChatMessage")
      .mockImplementation(async (_request, handlers) => {
        handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Answer" } });
        handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
      });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("First?");
    });
    await act(async () => {
      await result.current.submit("Follow-up?");
    });

    expect(sendSpy).toHaveBeenLastCalledWith(
      {
        question: "Follow-up?",
        history: [
          { role: "user", content: "First?" },
          { role: "assistant", content: "Answer" },
        ],
      },
      expect.any(Object),
    );
  });

  it("AC-002-003-001: citation event appends a citation to the assistant message", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Answer" } });
      handlers.onEvent({
        type: "citation",
        payload: {
          message_id: "m1",
          source_filename: "guide.md",
          snippet: "evidence",
          source_path: "/docs/guide.md",
          chunk_id: "c1",
          ordinal: 0,
        },
      });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });

    expect(result.current.messages.at(-1)?.citations).toEqual([
      {
        source_filename: "guide.md",
        snippet: "evidence",
        source_path: "/docs/guide.md",
        chunk_id: "c1",
        ordinal: 0,
      },
    ]);
  });

  it("AC-002-003-003: same-source citations stay as distinct entries", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "A" } });
      handlers.onEvent({
        type: "citation",
        payload: {
          message_id: "m1",
          source_filename: "guide.md",
          snippet: "first",
          source_path: "/docs/guide.md",
          chunk_id: "c1",
          ordinal: 0,
        },
      });
      handlers.onEvent({
        type: "citation",
        payload: {
          message_id: "m1",
          source_filename: "guide.md",
          snippet: "second",
          source_path: "/docs/guide.md",
          chunk_id: "c2",
          ordinal: 1,
        },
      });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });

    const citations = result.current.messages.at(-1)?.citations ?? [];
    expect(citations).toHaveLength(2);
    expect(citations.map((c) => c.chunk_id)).toEqual(["c1", "c2"]);
  });

  it("AC-002-003-004: refusal stream leaves citations undefined", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({
        type: "token",
        payload: { message_id: "m1", token: "I cannot answer from the available documents." },
      });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });

    expect(result.current.messages.at(-1)?.citations).toBeUndefined();
  });

  it("does not send a second message while streaming", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Partial" } });
      await new Promise(() => {});
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      void result.current.submit("First?");
    });
    await waitFor(() => expect(result.current.isStreaming).toBe(true));
    await act(async () => {
      await result.current.submit("Second?");
    });

    expect(api.sendChatMessage).toHaveBeenCalledTimes(1);
  });
});
