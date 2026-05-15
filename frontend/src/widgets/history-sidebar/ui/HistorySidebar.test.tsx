import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { HistorySidebar } from "./HistorySidebar";
import type { ConversationSummary } from "@shared/api";

const conversations: ConversationSummary[] = [
  {
    id: "conv-1",
    title: "First saved question",
    last_message_at: "2026-05-15T10:30:00Z",
  },
  {
    id: "conv-2",
    title: "Second saved question",
    last_message_at: "2026-05-14T09:15:00Z",
  },
];

describe("HistorySidebar", () => {
  it("AC-003-002-001: renders conversation titles and latest timestamps", () => {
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

  it("AC-003-002-003: renders empty state", () => {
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

  it("AC-003-002-004: row error renders and other rows remain clickable", async () => {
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

  it("AC-003-004-002: canceling delete keeps row and does not call delete callback", async () => {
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

  it("AC-003-004-001: confirming delete calls delete callback with conversation id", async () => {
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
