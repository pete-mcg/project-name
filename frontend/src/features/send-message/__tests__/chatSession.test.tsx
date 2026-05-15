import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useChatSession } from "../model/chatSession";
import * as api from "@shared/api";
import type { ConversationDetail } from "@shared/api";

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
      errorCode: "llm_stream_lost",
      errorHint: null,
    });
  });

  it("AC-004-001-003: model_failed error lands on assistant message with model hint", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "error",
        payload: {
          code: "model_failed",
          message: "Model 'phi3:mini' is not available.",
          recoverable: true,
          hint: "phi3:mini",
        },
      });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });

    expect(result.current.messages.at(-1)).toMatchObject({
      role: "assistant",
      status: "error",
      error: "Model 'phi3:mini' is not available.",
      errorCode: "model_failed",
      errorHint: "phi3:mini",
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
        conversation_id: null,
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

  it("AC-003-002-002: loadConversation replaces current messages with detail messages and citations", async () => {
    const detail: ConversationDetail = {
      id: "conv-1",
      created_at: "2026-05-15T10:00:00Z",
      last_message_at: "2026-05-15T10:01:00Z",
      messages: [
        {
          id: "user-1",
          role: "user",
          content: "Saved question?",
          created_at: "2026-05-15T10:00:00Z",
          status: "complete",
          citations: [],
        },
        {
          id: "assistant-1",
          role: "assistant",
          content: "Saved answer.",
          created_at: "2026-05-15T10:01:00Z",
          status: "complete",
          citations: [
            {
              source_filename: "guide.md",
              snippet: "saved evidence",
              source_path: "/docs/guide.md",
              chunk_id: "chunk-1",
              ordinal: 1,
            },
          ],
        },
      ],
    };
    const { result } = renderHook(() => useChatSession());

    act(() => result.current.loadConversation(detail));

    expect(result.current.conversationId).toBe("conv-1");
    expect(result.current.messages).toEqual([
      { id: "user-1", role: "user", content: "Saved question?", status: "complete" },
      {
        id: "assistant-1",
        role: "assistant",
        content: "Saved answer.",
        status: "complete",
        citations: detail.messages[1]!.citations,
      },
    ]);
  });

  it("sends the stored conversation id on follow-up submit", async () => {
    const sendSpy = vi
      .spyOn(api, "sendChatMessage")
      .mockImplementation(async (_request, handlers) => {
        handlers.onEvent({
          type: "token",
          payload: { message_id: "assistant-1", token: "Answer", conversation_id: "conv-1" },
        });
        handlers.onEvent({
          type: "done",
          payload: { message_id: "assistant-1", status: "complete" },
        });
      });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("First?");
    });
    await act(async () => {
      await result.current.submit("Second?");
    });

    expect(sendSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ conversation_id: "conv-1", question: "Second?" }),
      expect.any(Object),
    );
  });

  it("AC-003-001-003: saving_unavailable warning flips flag while answer completes", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "warning",
        payload: { code: "saving_unavailable", message: "Saving unavailable." },
      });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Answer" } });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });

    expect(result.current.savingUnavailable).toBe(true);
    expect(result.current.messages.at(-1)).toMatchObject({ content: "Answer", status: "complete" });
  });

  it("AC-003-003-001: startNewChat opens a fresh empty conversation with no prior context", async () => {
    const sendSpy = vi
      .spyOn(api, "sendChatMessage")
      .mockImplementation(async (_request, handlers) => {
        handlers.onEvent({
          type: "token",
          payload: { message_id: "assistant-1", token: "Answer", conversation_id: "conv-1" },
        });
        handlers.onEvent({
          type: "done",
          payload: { message_id: "assistant-1", status: "complete" },
        });
      });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("First?");
    });
    act(() => result.current.setInput("draft"));
    await act(async () => {
      await result.current.startNewChat();
    });

    expect(result.current.messages).toEqual([]);
    expect(result.current.conversationId).toBeNull();
    expect(result.current.input).toBe("");
    expect(result.current.isStreaming).toBe(false);

    await act(async () => {
      await result.current.submit("Second?");
    });

    expect(sendSpy).toHaveBeenLastCalledWith(
      {
        conversation_id: null,
        question: "Second?",
        history: [],
      },
      expect.any(Object),
    );
  });

  it("AC-003-003-003: startNewChat stops an active stream and clears the current view", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "token",
        payload: { message_id: "assistant-1", token: "Partial", conversation_id: "conv-1" },
      });
      await new Promise(() => {});
    });
    const stopSpy = vi.spyOn(api, "stopChatMessage").mockResolvedValue();
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      void result.current.submit("First?");
    });
    await waitFor(() => expect(result.current.isStreaming).toBe(true));
    await waitFor(() => expect(result.current.activeMessageId).toBe("assistant-1"));
    await act(async () => {
      await result.current.startNewChat();
    });

    expect(stopSpy).toHaveBeenCalledOnce();
    expect(stopSpy).toHaveBeenCalledWith("assistant-1");
    expect(result.current.messages).toEqual([]);
    expect(result.current.conversationId).toBeNull();
    expect(result.current.activeMessageId).toBeNull();
    expect(result.current.isStreaming).toBe(false);
  });

  it("invokes onOllamaUnreachable callback on error event with code ollama_unreachable", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "error",
        payload: {
          code: "ollama_unreachable",
          message: "Ollama is not reachable.",
          recoverable: true,
          hint: "ollama serve",
        },
      });
    });
    const onOllamaUnreachable = vi.fn();
    const { result } = renderHook(() => useChatSession({ onOllamaUnreachable }));

    await act(async () => {
      await result.current.submit("Q?");
    });

    expect(onOllamaUnreachable).toHaveBeenCalledWith("ollama serve");
  });

  it("preserves prior message history when ollama_unreachable error occurs", async () => {
    let call = 0;
    vi.spyOn(api, "sendChatMessage").mockImplementation(async (_request, handlers) => {
      call += 1;
      if (call === 1) {
        handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Answer" } });
        handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
      } else {
        handlers.onEvent({
          type: "error",
          payload: {
            code: "ollama_unreachable",
            message: "Ollama is not reachable.",
            recoverable: true,
            hint: "ollama serve",
          },
        });
      }
    });
    const { result } = renderHook(() => useChatSession({ onOllamaUnreachable: () => {} }));

    await act(async () => {
      await result.current.submit("First?");
    });
    await act(async () => {
      await result.current.submit("Second?");
    });

    const contents = result.current.messages.map((m) => m.content);
    expect(contents).toContain("First?");
    expect(contents).toContain("Answer");
    expect(contents).toContain("Second?");
    expect(result.current.messages.at(-1)).toMatchObject({
      role: "assistant",
      status: "error",
    });
  });

  it("AC-003-003-004: startNewChat keeps saving-unavailable state for in-memory chats", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "warning",
        payload: { code: "saving_unavailable", message: "Saving unavailable." },
      });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Answer" } });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "complete" } });
    });
    const { result } = renderHook(() => useChatSession());

    await act(async () => {
      await result.current.submit("Q?");
    });
    expect(result.current.savingUnavailable).toBe(true);
    await act(async () => {
      await result.current.startNewChat();
    });

    expect(result.current.messages).toEqual([]);
    expect(result.current.conversationId).toBeNull();
    expect(result.current.savingUnavailable).toBe(true);
  });
});
