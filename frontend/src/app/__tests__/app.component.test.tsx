import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "../app";
import * as api from "@shared/api";

describe("App", () => {
  beforeEach(() => {
    window.history.pushState(null, "", "/");
    vi.restoreAllMocks();
    vi.spyOn(api, "listFolders").mockResolvedValue({
      folders: [{ id: "folder-1", path: "/docs", addedAt: "2026-05-15T10:00:00Z" }],
      recoveryFailed: false,
    });
    vi.spyOn(api, "listConversations").mockResolvedValue([]);
    vi.spyOn(api, "getCurrentIndexingRun").mockResolvedValue(null);
    vi.spyOn(api, "getDocumentCount").mockResolvedValue({ count: 0 });
  });

  it("route renders Chat -> default route renders Chat", async () => {
    render(<App />);
    expect(await screen.findByRole("heading", { name: /chat/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/question/i)).toBeInTheDocument();
    expect(await screen.findByText(/no saved conversations/i)).toBeInTheDocument();
  });

  it("/settings route -> renders Settings", async () => {
    window.history.pushState(null, "", "/settings");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /settings/i })).toBeInTheDocument();
  });
});
