import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { SettingsPage } from "../ui/settings-page";
import * as api from "@shared/api";

const f = (id: string, path: string) => ({
  id,
  path,
  addedAt: "2026-01-01T00:00:00Z",
});

describe("SettingsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(api, "getCurrentIndexingRun").mockResolvedValue(null);
    vi.spyOn(api, "getDocumentCount").mockResolvedValue({ count: 0 });
    vi.spyOn(api, "getAvailableChatModels").mockResolvedValue({
      reachable: true,
      models: ["phi3:mini"],
      startCommand: "ollama serve",
    });
    vi.spyOn(api, "getChatModel").mockResolvedValue({ name: "phi3:mini" });
  });

  it("initial load is empty -> shows empty copy and Add folder button", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    render(<SettingsPage />);
    await screen.findByText(/No folders configured\./i);
    expect(screen.getByRole("button", { name: /add folder/i })).toBeInTheDocument();
  });

  it("valid folder is added -> row appears without refetch [AC-001-001-001, AC-001-001-002]", async () => {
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

  it("invalid submit -> shows alert, list unchanged [AC-001-001-003]", async () => {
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

  it("recoveryFailed -> shows distinct status notice [AC-004-003-003]", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: true,
    });
    render(<SettingsPage />);
    await screen.findByText(/No folders configured\./i);
    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent(/Previous folder settings could not be recovered/i);
  });

  it("the indexing section on Settings -> renders the indexing section on Settings", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [],
      recoveryFailed: false,
    });
    render(<SettingsPage />);
    await screen.findByRole("heading", { name: /indexing/i });
    expect(screen.getByRole("button", { name: /re-index/i })).toBeInTheDocument();
  });

  it("status summary loads -> displays document count [AC-001-003-001]", async () => {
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
      startedAt: "2026-05-15T10:00:00Z",
      finishedAt: "2026-05-15T10:00:01Z",
      errorReason: null,
    });
    vi.mocked(api.getDocumentCount).mockResolvedValueOnce({ count: 1 });
    render(<SettingsPage />);
    expect(await screen.findByText(/Queryable documents/i)).toHaveTextContent("1");
  });

  it("clicking Re-index triggers status -> refresh path", async () => {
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
      startedAt: "2026-05-15T10:00:00Z",
      finishedAt: null,
      errorReason: null,
    });
    vi.spyOn(api, "startIndexingRun").mockResolvedValueOnce({
      id: "run-1",
      status: "running",
      total: 0,
      processed: 0,
      skipped: 0,
      failed: 0,
      startedAt: "2026-05-15T10:00:00Z",
      finishedAt: null,
      errorReason: null,
    });
    render(<SettingsPage />);
    await screen.findByRole("button", { name: /re-index/i });
    await userEvent.click(screen.getByRole("button", { name: /re-index/i }));
    await screen.findByText("0 / 0");
    expect(api.getCurrentIndexingRun).toHaveBeenCalledTimes(2);
  });

  it("model picker selection changes -> persists and reflects selected model [AC-004-001-001]", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [f("a", "/docs")],
      recoveryFailed: false,
    });
    vi.mocked(api.getAvailableChatModels).mockResolvedValueOnce({
      reachable: true,
      models: ["phi3:mini", "llama3:8b"],
      startCommand: "ollama serve",
    });
    vi.mocked(api.getChatModel).mockResolvedValueOnce({ name: "phi3:mini" });
    const updateSpy = vi.spyOn(api, "updateChatModel").mockResolvedValueOnce({ name: "llama3:8b" });

    render(<SettingsPage />);

    const select = await screen.findByLabelText(/^Chat model$/);
    await userEvent.selectOptions(select, "llama3:8b");
    expect(updateSpy).toHaveBeenCalledWith("llama3:8b");
    expect(await screen.findByDisplayValue("llama3:8b")).toBeInTheDocument();
  });

  it("empty available model -> list renders install instructions [AC-004-001-002]", async () => {
    vi.spyOn(api, "listFolders").mockResolvedValueOnce({
      folders: [f("a", "/docs")],
      recoveryFailed: false,
    });
    vi.mocked(api.getAvailableChatModels).mockResolvedValueOnce({
      reachable: true,
      models: [],
      startCommand: "ollama serve",
    });

    render(<SettingsPage />);

    expect(await screen.findByText(/No local models detected/i)).toBeInTheDocument();
    expect(screen.getByText("ollama serve")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /refresh/i })).toBeInTheDocument();
  });
});
