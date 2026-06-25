import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ReindexButton } from "../ui/reindex-button";
import * as api from "@shared/api";

const status: api.IndexingRunStatus = {
  id: "run-1",
  status: "running",
  total: 0,
  processed: 0,
  skipped: 0,
  failed: 0,
  startedAt: "2026-05-15T10:00:00Z",
  finishedAt: null,
  errorReason: null,
};

describe("ReindexButton", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("button is clicked -> starts indexing disables while submitting and notifies parent [AC-001-003-002]", async () => {
    let resolveRun!: (value: api.IndexingRunStatus) => void;
    vi.spyOn(api, "startIndexingRun").mockReturnValueOnce(
      new Promise((resolve) => {
        resolveRun = resolve;
      }),
    );
    const onRunStarted = vi.fn();
    render(<ReindexButton onRunStarted={onRunStarted} />);
    const button = screen.getByRole("button", { name: /re-index/i });
    await userEvent.click(button);
    expect(button).toBeDisabled();
    resolveRun(status);
    await waitFor(() => expect(onRunStarted).toHaveBeenCalledWith("run-1"));
    expect(button).toBeEnabled();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("already-running response -> shows non-blocking notice [AC-001-003-003]", async () => {
    vi.spyOn(api, "startIndexingRun").mockRejectedValueOnce(
      new api.IndexingAlreadyRunningError(409, "indexing already running", "run-9"),
    );
    const onRunAlreadyRunning = vi.fn();
    render(<ReindexButton onRunAlreadyRunning={onRunAlreadyRunning} />);
    await userEvent.click(screen.getByRole("button", { name: /re-index/i }));
    const statusNode = await screen.findByRole("status");
    expect(statusNode).toHaveTextContent(/indexing is already underway/i);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(onRunAlreadyRunning).toHaveBeenCalledWith("run-9");
  });

  it("generic API failure -> renders an error alert and re-enables the button", async () => {
    vi.spyOn(api, "startIndexingRun").mockRejectedValueOnce(new Error("network down"));
    render(<ReindexButton />);
    const button = screen.getByRole("button", { name: /re-index/i });
    await userEvent.click(button);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/network down/i);
    expect(button).toBeEnabled();
  });
});
