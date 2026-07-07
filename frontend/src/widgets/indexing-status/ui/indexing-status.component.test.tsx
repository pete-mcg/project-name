import { act, render, screen } from "@testing-library/react";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { IndexingStatus } from "./indexing-status";
import * as api from "@shared/api";

vi.mock("@shared/api", async (importOriginal) => ({
  ...(await importOriginal<typeof api>()),
  getCurrentIndexingRun: vi.fn(),
  getDocumentCount: vi.fn(),
}));

const run = (overrides: Partial<api.IndexingRunStatus>): api.IndexingRunStatus => ({
  id: "run-1",
  status: "running",
  total: 5,
  processed: 2,
  skipped: 0,
  failed: 0,
  startedAt: "2026-05-15T10:00:00Z",
  finishedAt: null,
  errorReason: null,
  ...overrides,
});

describe("IndexingStatus", () => {
  beforeEach(() => {
    vi.mocked(api.getDocumentCount).mockResolvedValue({ count: 0 });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("running state -> shows processed / total and progress value [AC-001-004-001]", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(run({ processed: 2, total: 5 }));
    render(<IndexingStatus />);
    expect(await screen.findByText("2 / 5")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "40");
  });

  it("initial load is unresolved -> shows loading status", () => {
    vi.mocked(api.getCurrentIndexingRun).mockReturnValue(new Promise(() => {}));

    render(<IndexingStatus />);

    expect(screen.getByText(/loading indexing status/i)).toBeInTheDocument();
  });

  it("load failure with Error -> shows error message", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockRejectedValue(new Error("Index store unavailable"));

    render(<IndexingStatus />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/could not load indexing status/i);
    expect(alert).toHaveTextContent(/index store unavailable/i);
  });

  it("load failure with non-Error -> shows fallback message", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockRejectedValue("nope");

    render(<IndexingStatus />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/failed to load indexing status/i);
  });

  it("succeeded state -> shows indexed, skipped, and document count [AC-001-004-002]", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(
      run({ status: "succeeded", processed: 4, total: 5, skipped: 1 }),
    );
    vi.mocked(api.getDocumentCount).mockResolvedValue({ count: 4 });
    render(<IndexingStatus />);
    expect(await screen.findByText(/Indexed files/i)).toHaveTextContent("4");
    expect(screen.getByText(/Skipped files/i)).toHaveTextContent("1");
    expect(screen.getByText(/Queryable documents/i)).toHaveTextContent("4");
  });

  it("zero-file success -> renders distinct empty state without error [AC-001-004-003]", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(
      run({ status: "succeeded", processed: 0, total: 0, skipped: 0 }),
    );
    vi.mocked(api.getDocumentCount).mockResolvedValue({ count: 0 });
    render(<IndexingStatus />);
    expect(await screen.findByText(/No supported files found yet\./i)).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("failed state -> renders destructive error with retry guidance [AC-001-004-004]", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(
      run({ status: "failed", errorReason: "disk full" }),
    );
    render(<IndexingStatus />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/disk full/i);
    expect(alert).toHaveTextContent(/Partial progress was discarded/i);
  });

  it("failed state with null reason -> renders fallback failure message", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(
      run({ status: "failed", errorReason: null }),
    );

    render(<IndexingStatus />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/Indexing did not finish\./i);
    expect(alert).toHaveTextContent(/Partial progress was discarded/i);
  });

  it("no current run -> shows document count", async () => {
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(null);
    vi.mocked(api.getDocumentCount).mockResolvedValue({ count: 3 });

    render(<IndexingStatus />);

    expect(await screen.findByText(/No indexing runs yet/i)).toBeInTheDocument();
    expect(screen.getByText(/Queryable documents/i)).toHaveTextContent("3");
  });

  it("running state -> polls at documented interval", async () => {
    vi.useFakeTimers();
    vi.mocked(api.getCurrentIndexingRun)
      .mockResolvedValueOnce(run({ processed: 1, total: 2 }))
      .mockResolvedValueOnce(run({ processed: 2, total: 2 }));
    render(<IndexingStatus pollIntervalMs={2000} />);
    await act(async () => {});
    expect(screen.getByText("1 / 2")).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2000);
    });
    expect(screen.getByText("2 / 2")).toBeInTheDocument();
    expect(api.getCurrentIndexingRun).toHaveBeenCalledTimes(2);
  });

  it("terminal state -> stops polling", async () => {
    vi.useFakeTimers();
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValue(
      run({ status: "succeeded", processed: 1, total: 1 }),
    );
    render(<IndexingStatus pollIntervalMs={2000} />);
    await act(async () => {});
    expect(screen.getByText(/Indexed files/i)).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(4000);
    });
    expect(api.getCurrentIndexingRun).toHaveBeenCalledTimes(1);
  });
});
