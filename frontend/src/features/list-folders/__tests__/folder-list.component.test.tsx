import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { FolderList } from "../ui/folder-list";
import * as api from "@shared/api";

const f = (id: string, path: string) => ({
  id,
  path,
  addedAt: "2026-01-01T00:00:00Z",
});

describe("FolderList", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("no folders are provided -> renders empty state copy", () => {
    render(<FolderList folders={[]} onRemoved={() => {}} />);
    expect(screen.getByText(/No folders configured\./i)).toBeInTheDocument();
  });

  it("edge case two folders -> render as rows [AC-001-001-002]", () => {
    render(<FolderList folders={[f("a", "/x"), f("b", "/y")]} onRemoved={() => {}} />);
    expect(screen.getByText("/x")).toBeInTheDocument();
    expect(screen.getByText("/y")).toBeInTheDocument();
  });

  it("remove path is clicked -> invokes removeFolder and onRemoved", async () => {
    const removeSpy = vi.spyOn(api, "removeFolder").mockResolvedValueOnce();
    const onRemoved = vi.fn();
    render(<FolderList folders={[f("a", "/x")]} onRemoved={onRemoved} />);
    await userEvent.click(screen.getByRole("button", { name: /Remove folder \/x/i }));
    await waitFor(() => {
      expect(removeSpy).toHaveBeenCalledWith("a");
    });
    expect(onRemoved).toHaveBeenCalledWith("a");
  });
});
