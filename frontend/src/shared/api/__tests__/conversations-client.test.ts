import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  ConversationApiError,
  deleteConversation,
  getConversation,
  listConversations,
} from "../conversations";

const summary = {
  id: "c1",
  title: "First question?",
  lastMessageAt: "2026-05-15T12:00:00Z",
};

const detail = {
  id: "c1",
  createdAt: "2026-05-15T11:59:00Z",
  lastMessageAt: "2026-05-15T12:00:00Z",
  messages: [
    {
      id: "m1",
      role: "assistant",
      content: "Answer.",
      createdAt: "2026-05-15T12:00:00Z",
      status: "complete",
      citations: [
        {
          sourceFilename: "notes.txt",
          snippet: "alpha",
          sourcePath: "/docs/notes.txt",
          chunkId: "chunk-1",
          ordinal: 1,
        },
      ],
    },
  ],
};

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("conversations client", () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("conversations -> lists conversations", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(200, [summary]));

    await expect(listConversations()).resolves.toEqual([summary]);
    expect(fetchMock).toHaveBeenCalledWith("/api/conversations");
  });

  it("conversation detail with citations -> gets conversation detail with citations", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(200, detail));

    await expect(getConversation("c1")).resolves.toEqual(detail);
    expect(fetchMock).toHaveBeenCalledWith("/api/conversations/c1");
  });

  it("conversation -> deletes conversation", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));

    await expect(deleteConversation("c1")).resolves.toBeUndefined();
    expect(fetchMock).toHaveBeenCalledWith("/api/conversations/c1", { method: "DELETE" });
  });

  it("structured errors -> propagates structured errors", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(500, {
        detail: {
          code: "conversation_delete_failed",
          message: "Conversation deletion failed.",
        },
      }),
    );

    const err = await deleteConversation("c1").catch((error) => error);

    expect(err).toBeInstanceOf(ConversationApiError);
    expect(err).toMatchObject({
      status: 500,
      code: "conversation_delete_failed",
      detail: "Conversation deletion failed.",
    });
  });
});
