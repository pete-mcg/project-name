import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ChatPage } from "../ui/chat-page";
import * as api from "@shared/api";
import type { ConversationDetail, ConversationSummary } from "@shared/api";

describe("ChatPage", () => {
  beforeEach(() => {
    vi.spyOn(api, "listFolders").mockResolvedValue({
      folders: [folder()],
      recoveryFailed: false,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("chat input and message list -> renders chat input and message list", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    render(<ChatPage />);
    expect(await screen.findByRole("textbox", { name: /^Question$/ })).toBeInTheDocument();
    expect(screen.getByLabelText(/messages/i)).toBeInTheDocument();
    await screen.findByText(/no saved conversations/i);
  });

  it("folder load rejection -> shows no-folder recovery state", async () => {
    vi.mocked(api.listFolders).mockRejectedValueOnce(new Error("config unreadable"));
    vi.spyOn(api, "listConversations").mockResolvedValue([]);

    render(<ChatPage />);

    expect(await screen.findByRole("status")).toHaveTextContent(
      /previous folder settings could not be recovered/i,
    );
    expect(screen.getByText("No folders configured")).toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: /^Question$/ })).not.toBeInTheDocument();
  });

  it("initial history load rejection -> shows history error", async () => {
    vi.spyOn(api, "listConversations").mockRejectedValueOnce(new Error("history unavailable"));

    render(<ChatPage />);

    expect(await screen.findByText(/conversation history cannot be loaded/i)).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: /^Question$/ })).toBeInTheDocument();
  });

  it("conversation title and latest timestamp -> lists conversation title and latest timestamp [AC-003-002-001]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());

    render(<ChatPage />);

    expect(await screen.findByText("First saved question")).toBeInTheDocument();
    expect(screen.getByText("Second saved question")).toBeInTheDocument();
    expect(screen.getAllByText(/2026/)).toHaveLength(2);
  });

  it("opening history row -> loads messages and citations [AC-003-002-002]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "getConversation").mockResolvedValue(detail());

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /open conversation: first saved question/i }),
    );

    expect(await screen.findByText("Saved question?")).toBeInTheDocument();
    expect(screen.getByText("Saved answer.")).toBeInTheDocument();
    const marker = screen.getByRole("button", { name: /citation 1: guide\.md/i });
    await userEvent.click(marker);
    expect(screen.getByText("saved evidence")).toBeInTheDocument();
  });

  it("empty -> list renders empty state [AC-003-002-003]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);

    render(<ChatPage />);

    expect(
      await screen.findByText("No saved conversations - start a new chat"),
    ).toBeInTheDocument();
  });

  it("failed row -> shows inline error and another row still opens [AC-003-002-004]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "getConversation")
      .mockRejectedValueOnce(
        new api.ConversationApiError(
          500,
          "conversation_cannot_be_loaded",
          "Conversation cannot be loaded.",
        ),
      )
      .mockResolvedValueOnce(
        detail({ id: "conv-2", first: "Second question?", answer: "Second answer." }),
      );

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /open conversation: first saved question/i }),
    );
    const failedRow = await screen.findByRole("listitem", { name: /first saved question/i });
    expect(within(failedRow).getByText(/conversation cannot be loaded/i)).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: /open conversation: second saved question/i }),
    );
    expect(await screen.findByText("Second answer.")).toBeInTheDocument();
  });

  it("saving warning -> renders banner and answer stays visible [AC-003-001-003]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "warning",
        payload: { code: "saving_unavailable", message: "Saving unavailable." },
      });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Answer" } });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await waitFor(() => expect(screen.getByText("Answer")).toBeInTheDocument());
    expect(screen.getByRole("alert")).toHaveTextContent(/saving is unavailable/i);
    expect(screen.getByRole("alert")).toHaveTextContent(/current session will not persist/i);
  });

  it("New chat -> opens an empty chat without prior context [AC-003-003-001]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    const sendSpy = vi
      .spyOn(api, "sendChatMessage")
      .mockImplementation(async (_request, handlers) => {
        handlers.onEvent({
          type: "token",
          payload: { messageId: "assistant-1", token: "Answer", conversationId: "conv-1" },
        });
        handlers.onEvent({
          type: "done",
          payload: { messageId: "assistant-1", status: "complete" },
        });
      });

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "First?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByText("Answer");
    await userEvent.click(screen.getByRole("button", { name: /new chat/i }));

    expect(screen.queryByText("First?")).not.toBeInTheDocument();
    expect(screen.queryByText("Answer")).not.toBeInTheDocument();
    expect(screen.getByText("Ask a question about your indexed documents.")).toBeInTheDocument();

    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "Second?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(sendSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({ conversationId: null, history: [], question: "Second?" }),
      expect.any(Object),
    );
  });

  it("New chat -> preserves a saved prior conversation in history [AC-003-003-002]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "token",
        payload: { messageId: "assistant-1", token: "Answer", conversationId: "conv-1" },
      });
      handlers.onEvent({
        type: "done",
        payload: { messageId: "assistant-1", status: "complete" },
      });
    });

    render(<ChatPage />);
    expect(await screen.findByText("First saved question")).toBeInTheDocument();
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "First?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await screen.findByText("Answer");
    await userEvent.click(screen.getByRole("button", { name: /new chat/i }));

    expect(screen.getByText("First saved question")).toBeInTheDocument();
    expect(screen.getByText("Second saved question")).toBeInTheDocument();
  });

  it("history after a new saved conversation completes -> refreshes history after a new saved conversation completes", async () => {
    vi.spyOn(api, "listConversations")
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([
        {
          id: "conv-1",
          title: "Fresh saved question",
          lastMessageAt: "2026-05-15T10:30:00Z",
        },
      ]);
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "token",
        payload: { messageId: "assistant-1", token: "Answer", conversationId: "conv-1" },
      });
      handlers.onEvent({
        type: "done",
        payload: { messageId: "assistant-1", status: "complete" },
      });
    });

    render(<ChatPage />);
    await screen.findByText("No saved conversations - start a new chat");
    await userEvent.type(
      await screen.findByRole("textbox", { name: /^Question$/ }),
      "Fresh saved?",
    );
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(await screen.findByText("Fresh saved question")).toBeInTheDocument();
  });

  it("history refresh rejection after saved answer -> shows history error", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValueOnce([]).mockRejectedValueOnce(new Error());
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "token",
        payload: { messageId: "assistant-1", token: "Answer", conversationId: "conv-1" },
      });
      handlers.onEvent({
        type: "done",
        payload: { messageId: "assistant-1", status: "complete" },
      });
    });

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "Fresh?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(await screen.findByText(/conversation history cannot be loaded/i)).toBeInTheDocument();
    expect(screen.getByText("Answer")).toBeInTheDocument();
  });

  it("New chat -> stops active streaming before opening an empty chat [AC-003-003-003]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "token",
        payload: { messageId: "assistant-1", token: "Partial", conversationId: "conv-1" },
      });
      await new Promise(() => {});
    });
    const stopSpy = vi.spyOn(api, "stopChatMessage").mockResolvedValue();

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "First?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await screen.findByRole("button", { name: /stop/i });
    await userEvent.click(screen.getByRole("button", { name: /new chat/i }));

    expect(stopSpy).toHaveBeenCalledWith("assistant-1");
    expect(screen.getByText("Ask a question about your indexed documents.")).toBeInTheDocument();
  });

  it("New chat -> keeps save-unavailable banner [AC-003-003-004]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "warning",
        payload: { code: "saving_unavailable", message: "Saving unavailable." },
      });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Answer" } });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(/saving is unavailable/i),
    );
    await userEvent.click(screen.getByRole("button", { name: /new chat/i }));

    expect(screen.getByText("Ask a question about your indexed documents.")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/saving is unavailable/i);
    expect(screen.getByRole("alert")).toHaveTextContent(/will not persist/i);
  });

  it("confirmed -> delete removes row from history [AC-003-004-001]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    const deleteSpy = vi.spyOn(api, "deleteConversation").mockResolvedValue();

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /delete conversation: first saved question/i }),
    );
    await userEvent.click(screen.getByRole("button", { name: /delete$/i }));

    await waitFor(() => expect(deleteSpy).toHaveBeenCalledWith("conv-1"));
    expect(screen.queryByText("First saved question")).not.toBeInTheDocument();
    expect(screen.getByText("Second saved question")).toBeInTheDocument();
  });

  it("/llm/status reports unreachable on load -> shows Ollama-down screen [AC-004-002-001]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "fetchLlmStatus").mockResolvedValue({
      reachable: false,
      models: [],
      startCommand: "ollama serve",
      error: "connect error",
    });

    render(<ChatPage />);

    expect(await screen.findByText(/Ollama is not reachable/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry connection/i })).toBeInTheDocument();
  });

  it("reachable again -> clicking Retry dismisses the screen [AC-004-002-002]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "fetchLlmStatus")
      .mockResolvedValueOnce({
        reachable: false,
        models: [],
        startCommand: "ollama serve",
        error: null,
      })
      .mockResolvedValueOnce({
        reachable: true,
        models: ["phi3:mini"],
        startCommand: "ollama serve",
        error: null,
      });

    render(<ChatPage />);
    await screen.findByText(/Ollama is not reachable/i);
    await userEvent.click(screen.getByRole("button", { name: /retry connection/i }));

    await waitFor(() =>
      expect(screen.queryByText(/Ollama is not reachable/i)).not.toBeInTheDocument(),
    );
  });

  it("retry rejection -> keeps Ollama-down screen visible", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "fetchLlmStatus")
      .mockResolvedValueOnce({
        reachable: false,
        models: [],
        startCommand: "ollama serve",
        error: "connect error",
      })
      .mockRejectedValueOnce(new Error("still down"));

    render(<ChatPage />);
    await screen.findByText(/Ollama is not reachable/i);
    await userEvent.click(screen.getByRole("button", { name: /retry connection/i }));

    await waitFor(() =>
      expect(screen.getByRole("button", { name: /retry connection/i })).not.toBeDisabled(),
    );
    expect(screen.getByText(/Ollama is not reachable/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
  });

  it("mid-stream ollama unreachable -> shows screen without clearing history [AC-004-002-003]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "fetchLlmStatus").mockResolvedValue({
      reachable: true,
      models: ["phi3:mini"],
      startCommand: "ollama serve",
      error: null,
    });
    let sendCall = 0;
    vi.spyOn(api, "sendChatMessage").mockImplementation(async (_request, handlers) => {
      sendCall += 1;
      if (sendCall === 1) {
        handlers.onEvent({
          type: "token",
          payload: { messageId: "assistant-1", token: "Answer", conversationId: "conv-1" },
        });
        handlers.onEvent({
          type: "done",
          payload: { messageId: "assistant-1", status: "complete" },
        });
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

    render(<ChatPage />);
    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "First?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await screen.findByText("Answer");

    await userEvent.type(await screen.findByRole("textbox", { name: /^Question$/ }), "Second?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(await screen.findByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry connection/i })).toBeInTheDocument();
    expect(screen.getByText("First?")).toBeInTheDocument();
    expect(screen.getByText("Answer")).toBeInTheDocument();
    expect(screen.getByText("Second?")).toBeInTheDocument();
  });

  it("no folders -> shows empty state and opens Add folder dialog [AC-004-003-001]", async () => {
    vi.mocked(api.listFolders).mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    vi.spyOn(api, "listConversations").mockResolvedValue([]);

    render(<ChatPage />);

    expect(await screen.findByText("No folders configured")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /add folder/i }));

    expect(screen.getByRole("dialog", { name: /add folder/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/folder path/i)).toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: /^Question$/ })).not.toBeInTheDocument();
  });

  it("returning after last folder removal -> shows empty state again [AC-004-003-002]", async () => {
    vi.mocked(api.listFolders).mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    vi.spyOn(api, "listConversations").mockResolvedValue([]);

    render(<ChatPage />);

    expect(await screen.findByRole("button", { name: /add folder/i })).toBeInTheDocument();
    expect(screen.getByText(/add a folder before chatting/i)).toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: /^Question$/ })).not.toBeInTheDocument();
  });

  it("corrupted folder config -> shows recovery notice with empty state [AC-004-003-003]", async () => {
    vi.mocked(api.listFolders).mockResolvedValueOnce({
      folders: [],
      recoveryFailed: true,
    });
    vi.spyOn(api, "listConversations").mockResolvedValue([]);

    render(<ChatPage />);

    expect(await screen.findByRole("status")).toHaveTextContent(
      /previous folder settings could not be recovered/i,
    );
    expect(screen.getByRole("button", { name: /add folder/i })).toBeInTheDocument();
  });

  it("failed -> delete keeps row and shows destructive banner [AC-003-004-003]", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "deleteConversation").mockRejectedValue(
      new api.ConversationApiError(500, "conversation_delete_failed", "Deletion failed."),
    );

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /delete conversation: first saved question/i }),
    );
    await userEvent.click(screen.getByRole("button", { name: /delete$/i }));

    expect(await screen.findByText(/conversation could not be deleted/i)).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/deletion failed/i);
    expect(screen.getByText("First saved question")).toBeInTheDocument();
    expect(screen.getByText("Second saved question")).toBeInTheDocument();
  });

  it("selected conversation delete succeeds -> clears selected conversation", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "getConversation").mockResolvedValue(detail());
    const deleteSpy = vi.spyOn(api, "deleteConversation").mockResolvedValue();

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /open conversation: first saved question/i }),
    );
    expect(await screen.findByText("Saved answer.")).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: /delete conversation: first saved question/i }),
    );
    await userEvent.click(screen.getByRole("button", { name: /delete$/i }));

    await waitFor(() => expect(deleteSpy).toHaveBeenCalledWith("conv-1"));
    expect(screen.queryByText("Saved answer.")).not.toBeInTheDocument();
    expect(screen.getByText("Ask a question about your indexed documents.")).toBeInTheDocument();
  });

  it("generic open and delete failures -> shows fallback messages", async () => {
    vi.spyOn(api, "listConversations").mockResolvedValue(summaries());
    vi.spyOn(api, "getConversation").mockRejectedValueOnce(new Error("boom"));
    vi.spyOn(api, "deleteConversation").mockRejectedValueOnce(new Error("boom"));

    render(<ChatPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /open conversation: first saved question/i }),
    );
    expect(await screen.findByText(/^Conversation cannot be loaded\.$/)).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: /delete conversation: first saved question/i }),
    );
    await userEvent.click(screen.getByRole("button", { name: /delete$/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /conversation could not be deleted\. deletion failed\./i,
    );
    expect(screen.getByText("First saved question")).toBeInTheDocument();
  });
});

function folder() {
  return {
    id: "folder-1",
    path: "/docs",
    addedAt: "2026-05-15T10:00:00Z",
  };
}

function summaries(): ConversationSummary[] {
  return [
    {
      id: "conv-1",
      title: "First saved question",
      lastMessageAt: "2026-05-15T10:30:00Z",
    },
    {
      id: "conv-2",
      title: "Second saved question",
      lastMessageAt: "2026-05-14T09:15:00Z",
    },
  ];
}

function detail(opts: { id?: string; first?: string; answer?: string } = {}): ConversationDetail {
  return {
    id: opts.id ?? "conv-1",
    createdAt: "2026-05-15T10:00:00Z",
    lastMessageAt: "2026-05-15T10:01:00Z",
    messages: [
      {
        id: "user-1",
        role: "user",
        content: opts.first ?? "Saved question?",
        createdAt: "2026-05-15T10:00:00Z",
        status: "complete",
        citations: [],
      },
      {
        id: "assistant-1",
        role: "assistant",
        content: opts.answer ?? "Saved answer.",
        createdAt: "2026-05-15T10:01:00Z",
        status: "complete",
        citations: [
          {
            sourceFilename: "guide.md",
            snippet: "saved evidence",
            sourcePath: "/docs/guide.md",
            chunkId: "chunk-1",
            ordinal: 1,
          },
        ],
      },
    ],
  };
}
