import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { HistorySidebar } from "./history-sidebar";
import type { ConversationSummary } from "@shared/api";

const conversations: ConversationSummary[] = [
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

describe("HistorySidebar", () => {
  it("conversation titles and latest timestamps -> renders conversation titles and latest timestamps [AC-003-002-001]", () => {
    render(
      <HistorySidebar
        conversations={conversations}
        selectedConversationId={null}
        rowErrors={{}}
        onOpenConversation={() => {}}
      />,
    );

    expect(screen.getByText("First saved question")).toBeInTheDocument();
    expect(screen.getByText("Second saved question")).toBeInTheDocument();
    expect(screen.getAllByText(/2026/)).toHaveLength(2);
  });

  it("empty state -> renders empty state [AC-003-002-003]", () => {
    render(
      <HistorySidebar
        conversations={[]}
        selectedConversationId={null}
        rowErrors={{}}
        onOpenConversation={() => {}}
      />,
    );

    expect(screen.getByText("No saved conversations - start a new chat")).toBeInTheDocument();
  });

  it("row error -> renders and other rows remain clickable [AC-003-002-004]", async () => {
    const onOpenConversation = vi.fn();
    render(
      <HistorySidebar
        conversations={conversations}
        selectedConversationId={null}
        rowErrors={{ "conv-1": "Conversation cannot be loaded." }}
        onOpenConversation={onOpenConversation}
      />,
    );

    const failedRow = screen.getByRole("listitem", { name: /first saved question/i });
    expect(within(failedRow).getByText(/conversation cannot be loaded/i)).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: /open conversation: second saved question/i }),
    );
    expect(onOpenConversation).toHaveBeenCalledWith("conv-2");
  });

  it("canceling -> delete keeps row and does not call delete callback [AC-003-004-002]", async () => {
    const onDeleteConversation = vi.fn();
    render(
      <HistorySidebar
        conversations={conversations}
        selectedConversationId={null}
        rowErrors={{}}
        onOpenConversation={() => {}}
        onDeleteConversation={onDeleteConversation}
      />,
    );

    await userEvent.click(
      screen.getByRole("button", { name: /delete conversation: first saved question/i }),
    );
    expect(screen.getByRole("alertdialog")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /cancel/i }));

    expect(screen.getByText("First saved question")).toBeInTheDocument();
    expect(onDeleteConversation).not.toHaveBeenCalled();
  });

  it("confirming -> delete calls delete callback with conversation id [AC-003-004-001]", async () => {
    const onDeleteConversation = vi.fn();
    render(
      <HistorySidebar
        conversations={conversations}
        selectedConversationId={null}
        rowErrors={{}}
        onOpenConversation={() => {}}
        onDeleteConversation={onDeleteConversation}
      />,
    );

    await userEvent.click(
      screen.getByRole("button", { name: /delete conversation: second saved question/i }),
    );
    await userEvent.click(screen.getByRole("button", { name: /delete$/i }));

    expect(onDeleteConversation).toHaveBeenCalledWith("conv-2");
  });
});
