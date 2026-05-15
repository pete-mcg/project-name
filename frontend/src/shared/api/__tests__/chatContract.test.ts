import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ChatApiError,
  ChatCitationEventPayloadSchema,
  ChatDoneEventPayloadSchema,
  ChatErrorEventPayloadSchema,
  ChatMessageRequestSchema,
  ChatWarningEventPayloadSchema,
  sendChatMessage,
  stopChatMessage,
  ChatTokenEventPayloadSchema,
  type ChatStreamEvent,
} from "../chat";

function streamFromChunks(chunks: string[]) {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
}

function sse(event: string, data: unknown) {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

describe("chat API contract", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("parses chat message requests without trimming valid content", () => {
    expect(
      ChatMessageRequestSchema.parse({
        conversation_id: "conv-1",
        question: "  keep spaces  ",
        history: [{ role: "user", content: "previous" }],
      }),
    ).toEqual({
      conversation_id: "conv-1",
      question: "  keep spaces  ",
      history: [{ role: "user", content: "previous" }],
    });
  });

  it("defaults history to empty list", () => {
    expect(ChatMessageRequestSchema.parse({ question: "Hi?" }).history).toEqual([]);
  });

  it("parses SSE event payloads", () => {
    expect(
      ChatTokenEventPayloadSchema.parse({
        message_id: "m1",
        token: "Hi",
        conversation_id: "c1",
      }),
    ).toEqual({
      message_id: "m1",
      token: "Hi",
      conversation_id: "c1",
    });
    expect(
      ChatCitationEventPayloadSchema.parse({
        message_id: "m1",
        source_filename: "notes.txt",
        snippet: "alpha",
        source_path: "/docs/notes.txt",
        chunk_id: "chunk-1",
        ordinal: null,
      }),
    ).toEqual({
      message_id: "m1",
      source_filename: "notes.txt",
      snippet: "alpha",
      source_path: "/docs/notes.txt",
      chunk_id: "chunk-1",
      ordinal: null,
    });
    expect(
      ChatErrorEventPayloadSchema.parse({
        code: "llm_stream_lost",
        message: "Local model stream was interrupted.",
        recoverable: true,
        hint: null,
      }),
    ).toEqual({
      code: "llm_stream_lost",
      message: "Local model stream was interrupted.",
      recoverable: true,
      hint: null,
    });
    expect(ChatDoneEventPayloadSchema.parse({ message_id: "m1", status: "complete" })).toEqual({
      message_id: "m1",
      status: "complete",
    });
    expect(
      ChatWarningEventPayloadSchema.parse({ code: "saving_unavailable", message: "x" }),
    ).toEqual({
      code: "saving_unavailable",
      message: "x",
    });
  });

  it("AC-002-002-001 support: split SSE chunks containing token events parse in order", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          'event: token\ndata: {"message_id":"m1","token":"Hel',
          'lo"}\n\n',
          sse("token", { message_id: "m1", token: " world" }),
        ]),
        { status: 200 },
      ),
    );

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events).toEqual([
      { type: "token", payload: { message_id: "m1", token: "Hello", conversation_id: null } },
      { type: "token", payload: { message_id: "m1", token: " world", conversation_id: null } },
    ]);
  });

  it("parses citation error and done stream payloads with schemas", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          sse("citation", {
            message_id: "m1",
            source_filename: "notes.txt",
            snippet: "alpha",
            source_path: "/docs/notes.txt",
            chunk_id: "c1",
            ordinal: 1,
          }),
          sse("error", {
            code: "llm_stream_lost",
            message: "Lost",
            recoverable: true,
            hint: null,
          }),
          sse("done", { message_id: "m1", status: "stopped" }),
        ]),
        { status: 200 },
      ),
    );

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events.map((event) => event.type)).toEqual(["citation", "error", "done"]);
  });

  it("HTTP 400 empty input becomes ChatApiError with code empty_input", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      Response.json(
        { detail: { code: "empty_input", message: "Enter text first." } },
        { status: 400 },
      ),
    );

    await expect(
      sendChatMessage({ question: "", history: [] }, { onEvent: () => {} }),
    ).rejects.toMatchObject({
      name: "ChatApiError",
      status: 400,
      code: "empty_input",
      detail: "Enter text first.",
    } satisfies Partial<ChatApiError>);
  });

  it("stopChatMessage calls stop endpoint with POST", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(null, { status: 204 }));

    await stopChatMessage("m1");

    expect(fetchSpy).toHaveBeenCalledWith("/api/chat/messages/m1/stop", { method: "POST" });
  });
});
