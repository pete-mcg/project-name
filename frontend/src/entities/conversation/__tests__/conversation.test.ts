import { describe, expect, it } from "vitest";
import { conversationDetailToChatMessages } from "../model/conversation";
import type { ConversationDetail } from "@shared/api";

function detailWith(status: "complete" | "stopped" | "errored"): ConversationDetail {
  return {
    id: "conv-1",
    createdAt: "2026-05-15T10:00:00Z",
    lastMessageAt: "2026-05-15T10:01:00Z",
    messages: [
      {
        id: "msg-1",
        role: "assistant",
        content: "Answer",
        createdAt: "2026-05-15T10:01:00Z",
        status,
        citations: [],
      },
    ],
  };
}

describe("conversationDetailToChatMessages", () => {
  it("complete messages -> maps complete messages", () => {
    expect(conversationDetailToChatMessages(detailWith("complete"))).toEqual([
      { id: "msg-1", role: "assistant", content: "Answer", status: "complete" },
    ]);
  });

  it("stopped messages -> maps stopped messages", () => {
    expect(conversationDetailToChatMessages(detailWith("stopped"))[0]?.status).toBe("stopped");
  });

  it("errored messages to chat error status -> maps errored messages to chat error status", () => {
    expect(conversationDetailToChatMessages(detailWith("errored"))[0]?.status).toBe("error");
  });

  it("citations on loaded assistant messages -> keeps citations on loaded assistant messages", () => {
    const detail = detailWith("complete");
    detail.messages[0]!.citations = [
      {
        sourceFilename: "guide.md",
        snippet: "evidence",
        sourcePath: "/docs/guide.md",
        chunkId: "chunk-1",
        ordinal: 1,
      },
    ];

    expect(conversationDetailToChatMessages(detail)[0]?.citations).toEqual(
      detail.messages[0]!.citations,
    );
  });
});
