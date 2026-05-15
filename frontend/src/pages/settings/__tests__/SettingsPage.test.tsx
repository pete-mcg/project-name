import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { SettingsPage } from "../ui/SettingsPage";
import * as api from "@shared/api";

const f = (id: string, path: string) => ({
  id,
  path,
  added_at: "2026-01-01T00:00:00Z",
});

describe("SettingsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(api, "getCurrentIndexingRun").mockResolvedValue(null);
    vi.spyOn(api, "getDocumentCount").mockResolvedValue({ count: 0 });
  });

  it("initial load empty → empty copy + Add folder button", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    render(<SettingsPage />);
    await screen.findByText(/No folders configured\./i);
    expect(screen.getByRole("button", { name: /add folder/i })).toBeInTheDocument();
  });

  it("AC-001-001-001 / AC-001-001-002: add valid folder → row appears without refetch", async () => {
    const listSpy = vi
      .spyOn(api, "listFolders")
      .mockResolvedValueOnce({ folders: [], recoveryFailed: false });
    vi.spyOn(api, "addFolder").mockResolvedValueOnce(f("a", "/x"));
    render(<SettingsPage />);
    await screen.findByText(/No folders configured\./i);
    await userEvent.click(screen.getByRole("button", { name: /add folder/i }));
    const input = await screen.findByLabelText(/folder path/i);
    await userEvent.type(input, "/x");
    await userEvent.click(screen.getByRole("button", { name: /^add$/i }));
    await screen.findByText("/x");
    expect(listSpy).toHaveBeenCalledTimes(1);
  });

  it("AC-001-001-003: invalid submit shows alert, list unchanged", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [f("a", "/existing")],
      recoveryFailed: false,
    });
    vi.spyOn(api, "addFolder").mockRejectedValueOnce(
      new api.FolderApiError(400, "Folder cannot be used"),
    );
    render(<SettingsPage />);
    await screen.findByText("/existing");
    await userEvent.click(screen.getByRole("button", { name: /add folder/i }));
    const input = await screen.findByLabelText(/folder path/i);
    await userEvent.type(input, "/bad");
    await userEvent.click(screen.getByRole("button", { name: /^add$/i }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/Folder cannot be used/);
    expect(screen.getByText("/existing")).toBeInTheDocument();
    expect(screen.queryByText("/bad")).not.toBeInTheDocument();
  });

  it("AC-004-003-003: recoveryFailed shows distinct status notice", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: true,
    });
    render(<SettingsPage />);
    await screen.findByText(/No folders configured\./i);
    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent(/Previous folder settings could not be recovered/i);
  });

  it("renders the indexing section on Settings", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    render(<SettingsPage />);
    await screen.findByRole("heading", { name: /indexing/i });
    expect(screen.getByRole("button", { name: /re-index/i })).toBeInTheDocument();
  });

  it("AC-001-003-001: status summary displays document count", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [f("a", "/docs")],
      recoveryFailed: false,
    });
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValueOnce({
      id: "run-1",
      status: "succeeded",
      total: 1,
      processed: 1,
      skipped: 0,
      failed: 0,
      started_at: "2026-05-15T10:00:00Z",
      finished_at: "2026-05-15T10:00:01Z",
      error_reason: null,
    });
    vi.mocked(api.getDocumentCount).mockResolvedValueOnce({ count: 1 });
    render(<SettingsPage />);
    expect(await screen.findByText(/Queryable documents/i)).toHaveTextContent("1");
  });

  it("clicking Re-index triggers status refresh path", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    vi.mocked(api.getCurrentIndexingRun).mockResolvedValueOnce(null).mockResolvedValueOnce({
      id: "run-1",
      status: "running",
      total: 0,
      processed: 0,
      skipped: 0,
      failed: 0,
      started_at: "2026-05-15T10:00:00Z",
      finished_at: null,
      error_reason: null,
    });
    vi.spyOn(api, "startIndexingRun").mockResolvedValueOnce({
      id: "run-1",
      status: "running",
      total: 0,
      processed: 0,
      skipped: 0,
      failed: 0,
      started_at: "2026-05-15T10:00:00Z",
      finished_at: null,
      error_reason: null,
    });
    render(<SettingsPage />);
    await screen.findByRole("button", { name: /re-index/i });
    await userEvent.click(screen.getByRole("button", { name: /re-index/i }));
    await screen.findByText("0 / 0");
    expect(api.getCurrentIndexingRun).toHaveBeenCalledTimes(2);
  });
});
