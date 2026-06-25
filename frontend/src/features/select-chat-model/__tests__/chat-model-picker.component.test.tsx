import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChatModelPicker, type ChatModelState } from "../ui/chat-model-picker";

describe("ChatModelPicker", () => {
  it("options and selects another model -> renders options and selects another model [AC-004-001-001]", async () => {
    const state: ChatModelState = {
      status: "ready",
      available: ["phi3:mini", "llama3:8b"],
      selected: "phi3:mini",
      startCommand: "ollama serve",
    };
    const onSelect = vi.fn();

    render(<ChatModelPicker state={state} onSelect={onSelect} onRefresh={() => {}} />);

    expect(screen.getByRole("option", { name: "phi3:mini" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "llama3:8b" })).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText(/^Chat model$/), "llama3:8b");
    expect(onSelect).toHaveBeenCalledWith("llama3:8b");
  });

  it("no-models -> renders install instructions and ollama serve command [AC-004-001-002]", () => {
    render(
      <ChatModelPicker
        state={{ status: "no-models", startCommand: "ollama serve" }}
        onSelect={() => {}}
        onRefresh={() => {}}
      />,
    );

    expect(screen.getByText(/No local models detected/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByText(/ollama pull phi3:mini/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /refresh/i })).toBeInTheDocument();
  });

  it("unreachable -> renders same instructions block", () => {
    render(
      <ChatModelPicker
        state={{ status: "unreachable", startCommand: "ollama serve" }}
        onSelect={() => {}}
        onRefresh={() => {}}
      />,
    );

    expect(screen.getByText(/No local models detected/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByText(/ollama pull phi3:mini/i)).toBeInTheDocument();
  });

  it("selection error in alert -> renders selection error in alert", () => {
    render(
      <ChatModelPicker
        state={{
          status: "ready",
          available: ["phi3:mini"],
          selected: "phi3:mini",
          startCommand: "ollama serve",
        }}
        onSelect={() => {}}
        onRefresh={() => {}}
        selectError="Model name cannot be empty."
      />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(/model name cannot be empty/i);
  });
});
