import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { OllamaUnreachableScreen } from "../ollama-unreachable-screen";

describe("OllamaUnreachableScreen", () => {
  it("AC-004-002-001: shows message, start command, and Retry", () => {
    render(
      <OllamaUnreachableScreen
        startCommand="ollama serve"
        errorDetail={null}
        onRetry={() => {}}
        isRetrying={false}
      />,
    );
    expect(screen.getByText(/Ollama is not reachable/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Retry connection/i })).toBeInTheDocument();
  });

  it("invokes onRetry when Retry clicked", async () => {
    const onRetry = vi.fn();
    render(
      <OllamaUnreachableScreen
        startCommand="ollama serve"
        errorDetail={null}
        onRetry={onRetry}
        isRetrying={false}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Retry connection/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("disables Retry while isRetrying", () => {
    render(
      <OllamaUnreachableScreen
        startCommand="ollama serve"
        errorDetail={null}
        onRetry={() => {}}
        isRetrying={true}
      />,
    );
    expect(screen.getByRole("button", { name: /Retry connection/i })).toBeDisabled();
  });

  it("renders optional error detail when provided", () => {
    render(
      <OllamaUnreachableScreen
        startCommand="ollama serve"
        errorDetail="connect error: not known"
        onRetry={() => {}}
        isRetrying={false}
      />,
    );
    expect(screen.getByText(/connect error: not known/)).toBeInTheDocument();
  });
});
