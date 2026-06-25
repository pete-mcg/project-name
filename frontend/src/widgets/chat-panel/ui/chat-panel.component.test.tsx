import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ChatPanel } from "./chat-panel";
import * as api from "@shared/api";

describe("ChatPanel", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("empty input cannot send and whitespace -> shows prompt [AC-002-001-003]", async () => {
    const sendSpy = vi.spyOn(api, "sendChatMessage").mockResolvedValue();
    render(<ChatPanel />);

    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    await userEvent.type(screen.getByLabelText(/question/i), "   ");

    expect(screen.getByText(/enter a question first/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    expect(sendSpy).not.toHaveBeenCalled();
  });

  it("streamed token events -> appear progressively in assistant message [AC-002-002-001]", async () => {
    let release!: () => void;
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Hel" } });
      await new Promise<void>((resolve) => {
        release = resolve;
      });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "lo" } });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Where?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByText("Hel");
    expect(screen.getByText("Hel")).toBeInTheDocument();
    release();
    await screen.findByText("Hello");
  });

  it("button calls stop endpoint and partial text remains -> stop button calls stop endpoint and partial text remains [AC-002-002-002]", async () => {
    let release!: () => void;
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Partial" } });
      await new Promise<void>((resolve) => {
        release = resolve;
      });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "stopped" } });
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

  it("assistant message -> renders citation marker [AC-002-003-001]", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Answer" } });
      handlers.onEvent({
        type: "citation",
        payload: {
          messageId: "m1",
          sourceFilename: "guide.md",
          snippet: "evidence one",
          sourcePath: "/docs/guide.md",
          chunkId: "c1",
          ordinal: 0,
        },
      });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByRole("button", { name: /citation 1: guide\.md/i });
    expect(screen.queryByText("evidence one")).not.toBeInTheDocument();
  });

  it("citation marker is clicked -> expands the snippet [AC-002-003-002]", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "A" } });
      handlers.onEvent({
        type: "citation",
        payload: {
          messageId: "m1",
          sourceFilename: "guide.md",
          snippet: "evidence one",
          sourcePath: "/docs/guide.md",
          chunkId: "c1",
          ordinal: 0,
        },
      });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    const marker = await screen.findByRole("button", { name: /citation 1: guide\.md/i });
    await userEvent.click(marker);
    expect(screen.getByText("evidence one")).toBeInTheDocument();
  });

  it("same-source citations -> render as separate markers [AC-002-003-003]", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "A" } });
      handlers.onEvent({
        type: "citation",
        payload: {
          messageId: "m1",
          sourceFilename: "guide.md",
          snippet: "first snippet",
          sourcePath: "/docs/guide.md",
          chunkId: "c1",
          ordinal: 0,
        },
      });
      handlers.onEvent({
        type: "citation",
        payload: {
          messageId: "m1",
          sourceFilename: "guide.md",
          snippet: "second snippet",
          sourcePath: "/docs/guide.md",
          chunkId: "c2",
          ordinal: 1,
        },
      });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByRole("button", { name: /citation 1: guide\.md/i });
    expect(screen.getByRole("button", { name: /citation 2: guide\.md/i })).toBeInTheDocument();
  });

  it("refusal stream -> renders no citation markers [AC-002-003-004]", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({
        type: "token",
        payload: { messageId: "m1", token: "I cannot answer from the available documents." },
      });
      handlers.onEvent({ type: "done", payload: { messageId: "m1", status: "complete" } });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Q?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    await screen.findByText(/I cannot answer/i);
    expect(screen.queryByRole("region", { name: /citations/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /citation/i })).not.toBeInTheDocument();
  });

  it("stream error -> keeps partial answer and renders inline error [AC-002-002-003]", async () => {
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "" } });
      handlers.onEvent({ type: "token", payload: { messageId: "m1", token: "Partial" } });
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
    expect(
      screen.queryByRole("button", { name: /choose a different model/i }),
    ).not.toBeInTheDocument();
  });

  it("model failed error -> renders picker CTA and navigates [AC-004-001-003]", async () => {
    const pushSpy = vi.spyOn(window.history, "pushState");
    const popStateSpy = vi.fn();
    window.addEventListener("popstate", popStateSpy);
    vi.spyOn(api, "sendChatMessage").mockImplementationOnce(async (_request, handlers) => {
      handlers.onEvent({
        type: "error",
        payload: {
          code: "model_failed",
          message: "Model 'phi3:mini' is not available.",
          recoverable: true,
          hint: "phi3:mini",
        },
      });
    });
    render(<ChatPanel />);

    await userEvent.type(screen.getByLabelText(/question/i), "Where?");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));

    expect(await screen.findByText(/Model 'phi3:mini' is not available/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /choose a different model/i }));
    expect(pushSpy).toHaveBeenCalledWith(null, "", "/settings#chat-model-picker");
    expect(popStateSpy).toHaveBeenCalledOnce();
    window.removeEventListener("popstate", popStateSpy);
  });
});
