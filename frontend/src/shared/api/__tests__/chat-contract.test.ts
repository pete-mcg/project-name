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

  it("chat message requests without trimming valid content -> parses chat message requests without trimming valid content", () => {
    expect(
      ChatMessageRequestSchema.parse({
        conversationId: "conv-1",
        question: "  keep spaces  ",
        history: [{ role: "user", content: "previous" }],
      }),
    ).toEqual({
      conversationId: "conv-1",
      question: "  keep spaces  ",
      history: [{ role: "user", content: "previous" }],
    });
  });

  it("history to empty list -> defaults history to empty list", () => {
    expect(ChatMessageRequestSchema.parse({ question: "Hi?" }).history).toEqual([]);
  });

  it("SSE event payloads -> parses SSE event payloads", () => {
    expect(
      ChatTokenEventPayloadSchema.parse({
        messageId: "m1",
        token: "Hi",
        conversationId: "c1",
      }),
    ).toEqual({
      messageId: "m1",
      token: "Hi",
      conversationId: "c1",
    });
    expect(
      ChatCitationEventPayloadSchema.parse({
        messageId: "m1",
        sourceFilename: "notes.txt",
        snippet: "alpha",
        sourcePath: "/docs/notes.txt",
        chunkId: "chunk-1",
        ordinal: null,
      }),
    ).toEqual({
      messageId: "m1",
      sourceFilename: "notes.txt",
      snippet: "alpha",
      sourcePath: "/docs/notes.txt",
      chunkId: "chunk-1",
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
    expect(ChatDoneEventPayloadSchema.parse({ messageId: "m1", status: "complete" })).toEqual({
      messageId: "m1",
      status: "complete",
    });
    expect(
      ChatWarningEventPayloadSchema.parse({ code: "saving_unavailable", message: "x" }),
    ).toEqual({
      code: "saving_unavailable",
      message: "x",
    });
  });

  it("support: split SSE chunks containing token events -> parse in order [AC-002-002-001]", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          'event: token\ndata: {"messageId":"m1","token":"Hel',
          'lo"}\n\n',
          sse("token", { messageId: "m1", token: " world" }),
        ]),
        { status: 200 },
      ),
    );

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events).toEqual([
      { type: "token", payload: { messageId: "m1", token: "Hello" } },
      { type: "token", payload: { messageId: "m1", token: " world" } },
    ]);
  });

  it("citation error and done stream payloads with schemas -> parses citation error and done stream payloads with schemas", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          sse("citation", {
            messageId: "m1",
            sourceFilename: "notes.txt",
            snippet: "alpha",
            sourcePath: "/docs/notes.txt",
            chunkId: "c1",
            ordinal: 1,
          }),
          sse("error", {
            code: "llm_stream_lost",
            message: "Lost",
            recoverable: true,
            hint: null,
          }),
          sse("done", { messageId: "m1", status: "stopped" }),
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

  it("SSE comments blank lines and unknown events -> ignores non-contract frames", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          ": keepalive\n\n",
          "\n",
          sse("unknown", { messageId: "m1", token: "ignored" }),
          "data: {}\n\n",
          "event: token\n\n",
          sse("token", { messageId: "m1", token: "kept" }),
        ]),
        { status: 200 },
      ),
    );

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events).toEqual([{ type: "token", payload: { messageId: "m1", token: "kept" } }]);
  });

  it("CRLF SSE frames -> parses frames split by Windows line endings", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        streamFromChunks([
          'event: token\r\ndata: {"messageId":"m1","token":"Hi"}\r\n\r\n',
          'event: done\r\ndata: {"messageId":"m1","status":"complete"}\r\n\r\n',
        ]),
        { status: 200 },
      ),
    );

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events).toEqual([
      { type: "token", payload: { messageId: "m1", token: "Hi" } },
      { type: "done", payload: { messageId: "m1", status: "complete" } },
    ]);
  });

  it("response without body -> completes without events", async () => {
    const events: ChatStreamEvent[] = [];
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response(null, { status: 200 }));

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: (event) => events.push(event) },
    );

    expect(events).toEqual([]);
  });

  it("request AbortSignal -> passes signal to fetch", async () => {
    const controller = new AbortController();
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(streamFromChunks([]), { status: 200 }));

    await sendChatMessage(
      { question: "Q?", history: [] },
      { onEvent: () => {} },
      { signal: controller.signal },
    );

    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/chat/messages",
      expect.objectContaining({ signal: controller.signal }),
    );
  });

  it("HTTP 400 empty input -> throws ChatApiError with code empty_input", async () => {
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

  it("stopChatMessage -> calls stop endpoint with POST", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(null, { status: 204 }));

    await stopChatMessage("m1");

    expect(fetchSpy).toHaveBeenCalledWith("/api/chat/messages/m1/stop", { method: "POST" });
  });

  it("stopChatMessage non-204 error -> throws ChatApiError detail", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      Response.json(
        { detail: { code: "stop_failed", message: "Could not stop message." } },
        { status: 409 },
      ),
    );

    await expect(stopChatMessage("m1")).rejects.toMatchObject({
      name: "ChatApiError",
      status: 409,
      code: "stop_failed",
      detail: "Could not stop message.",
    } satisfies Partial<ChatApiError>);
  });
});
