import { describe, expect, it } from "vitest";
import { conversationDetailToChatMessages } from "../model/conversation";
import type { ConversationDetail } from "@shared/api";

function detailWith(status: "complete" | "stopped" | "errored"): ConversationDetail {
  return {
    id: "conv-1",
    created_at: "2026-05-15T10:00:00Z",
    last_message_at: "2026-05-15T10:01:00Z",
    messages: [
      {
        id: "msg-1",
        role: "assistant",
        content: "Answer",
        created_at: "2026-05-15T10:01:00Z",
        status,
        citations: [],
      },
    ],
  };
}

describe("conversationDetailToChatMessages", () => {
  it("maps complete messages", () => {
    expect(conversationDetailToChatMessages(detailWith("complete"))).toEqual([
      { id: "msg-1", role: "assistant", content: "Answer", status: "complete" },
    ]);
  });

  it("maps stopped messages", () => {
    expect(conversationDetailToChatMessages(detailWith("stopped"))[0]?.status).toBe("stopped");
  });

  it("maps errored messages to chat error status", () => {
    expect(conversationDetailToChatMessages(detailWith("errored"))[0]?.status).toBe("error");
  });

  it("keeps citations on loaded assistant messages", () => {
    const detail = detailWith("complete");
    detail.messages[0]!.citations = [
      {
        source_filename: "guide.md",
        snippet: "evidence",
        source_path: "/docs/guide.md",
        chunk_id: "chunk-1",
        ordinal: 1,
      },
    ];

    expect(conversationDetailToChatMessages(detail)[0]?.citations).toEqual(
      detail.messages[0]!.citations,
    );
  });
});
