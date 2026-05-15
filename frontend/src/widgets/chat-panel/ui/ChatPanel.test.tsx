import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ChatPanel } from "./ChatPanel";
import * as api from "@shared/api";

describe("ChatPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("AC-002-001-003: empty input cannot send and whitespace shows prompt", async () => {
    const sendSpy = vi.spyOn(api, "sendChatMessage").mockResolvedValue();
    render(<ChatPanel />);

    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    await userEvent.type(screen.getByLabelText(/question/i), "   ");

    expect(screen.getByText(/enter a question first/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    expect(sendSpy).not.toHaveBeenCalled();
  });

  it("AC-002-002-001: streamed tokens appear progressively in assistant message", async () => {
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
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Where?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByText("Hel");
    expect(screen.getByText("Hel")).toBeInTheDocument();
    release();
    await screen.findByText("Hello");
  });

  it("AC-002-002-002: stop button calls stop endpoint and partial text remains", async () => {
    let release!: () => void;
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { message_id: "m1", token: "Partial" } });
      await new Promise<void>((resolve) => {
        release = resolve;
      });
      handlers.onEvent({ type: "done", payload: { message_id: "m1", status: "stopped" } });
    });
    const stopSpy = vi.spyOn(api, "stopChatMessage").mockResolvedValue();
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Where?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await screen.findByText("Partial");
    await userEvent.click(screen.getByRole("button", { name: /stop/i }));

    expect(stopSpy).toHaveBeenCalledWith("m1");
    expect(screen.getByText("Partial")).toBeInTheDocument();
    release();
    await screen.findByText(/stopped/i);
    expect(screen.getByText("Partial")).toBeInTheDocument();
  });

  it("AC-002-002-003: stream error keeps partial answer and renders inline error", async () => {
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
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Where?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await waitFor(() => expect(screen.getByText("Partial")).toBeInTheDocument());
    expect(screen.getByRole("alert")).toHaveTextContent(/local model stream was interrupted/i);
  });
});
