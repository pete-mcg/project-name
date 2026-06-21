import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { NoFoldersEmptyState } from "../no-folders-empty-state";

describe("NoFoldersEmptyState", () => {
  it("AC-004-003-001: renders Add folder CTA and explains folders are required before chatting", async () => {
    const onAddFolder = vi.fn();

    render(<NoFoldersEmptyState recoveryFailed={false} onAddFolder={onAddFolder} />);

    expect(screen.getByText("No folders configured")).toBeInTheDocument();
    expect(screen.getByText(/add a folder before chatting/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /add folder/i }));

    expect(onAddFolder).toHaveBeenCalledOnce();
  });

  it("AC-004-003-003: renders recovery notice when previous folder settings could not be recovered", () => {
    render(<NoFoldersEmptyState recoveryFailed={true} onAddFolder={vi.fn()} />);

    expect(screen.getByRole("status")).toHaveTextContent(
      /previous folder settings could not be recovered/i,
    );
  });

  it("does not render recovery notice when recoveryFailed is false", () => {
    render(<NoFoldersEmptyState recoveryFailed={false} onAddFolder={vi.fn()} />);

    expect(
      screen.queryByText(/previous folder settings could not be recovered/i),
    ).not.toBeInTheDocument();
  });
});
