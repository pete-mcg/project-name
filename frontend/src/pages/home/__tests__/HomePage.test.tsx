import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { HomePage } from "../HomePage";
import * as api from "@shared/api";

describe("HomePage", () => {
  it('shows "Backend: ok" when health client resolves ok', async () => {
    vi.spyOn(api, "fetchHealth").mockResolvedValueOnce({ status: "ok" });
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText("Backend: ok")).toBeInTheDocument();
    });
  });

  it('shows "Backend: unreachable" when health client rejects', async () => {
    vi.spyOn(api, "fetchHealth").mockRejectedValueOnce(new Error("boom"));
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText("Backend: unreachable")).toBeInTheDocument();
    });
  });
});
