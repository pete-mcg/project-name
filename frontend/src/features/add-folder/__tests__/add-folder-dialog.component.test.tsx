import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { AddFolderDialog } from "../ui/add-folder-dialog";
import * as api from "@shared/api";

const sampleFolder = {
  id: "f1",
  path: "/abs/path",
  addedAt: "2026-01-01T00:00:00Z",
};

describe("AddFolderDialog", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("happy path submit valid path -> calls addFolder and fires onAdded [AC-001-001-001]", async () => {
    const spy = vi.spyOn(api, "addFolder").mockResolvedValueOnce(sampleFolder);
    const onAdded = vi.fn();
    const onOpenChange = vi.fn();
    render(<AddFolderDialog open={true} onOpenChange={onOpenChange} onAdded={onAdded} />);
    const input = await screen.findByLabelText(/folder path/i);
    await userEvent.type(input, "/abs/path");
    await userEvent.click(screen.getByRole("button", { name: /add/i }));
    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith({ path: "/abs/path" });
    });
    expect(onAdded).toHaveBeenCalledWith(sampleFolder);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("unhappy path -> shows backend detail in alert, no onAdded, stays open [AC-001-001-003]", async () => {
    vi.spyOn(api, "addFolder").mockRejectedValueOnce(
      new api.FolderApiError(400, "Folder cannot be used: not a directory"),
    );
    const onAdded = vi.fn();
    const onOpenChange = vi.fn();
    render(<AddFolderDialog open={true} onOpenChange={onOpenChange} onAdded={onAdded} />);
    const input = await screen.findByLabelText(/folder path/i);
    await userEvent.type(input, "/bad");
    await userEvent.click(screen.getByRole("button", { name: /add/i }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/Folder cannot be used: not a directory/);
    expect(onAdded).not.toHaveBeenCalled();
    expect(onOpenChange).not.toHaveBeenCalledWith(false);
  });

  it("path non-blank (trim) -> submit disabled", async () => {
    render(<AddFolderDialog open={true} onOpenChange={() => {}} onAdded={() => {}} />);
    const submit = await screen.findByRole("button", { name: /add/i });
    expect(submit).toBeDisabled();
    const input = screen.getByLabelText(/folder path/i);
    await userEvent.type(input, "   ");
    expect(submit).toBeDisabled();
    await userEvent.type(input, "/x");
    expect(submit).toBeEnabled();
  });
});
