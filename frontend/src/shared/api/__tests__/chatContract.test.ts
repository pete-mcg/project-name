import { describe, expect, it } from "vitest";
import {
  ChatCitationEventPayloadSchema,
  ChatDoneEventPayloadSchema,
  ChatErrorEventPayloadSchema,
  ChatMessageRequestSchema,
  ChatTokenEventPayloadSchema,
} from "../chat";

describe("chat API contract", () => {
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
    expect(ChatTokenEventPayloadSchema.parse({ message_id: "m1", token: "Hi" })).toEqual({
      message_id: "m1",
      token: "Hi",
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
  });
});
