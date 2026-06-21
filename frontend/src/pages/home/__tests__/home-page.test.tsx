import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import { HomePage } from "../ui/home-page";
import * as api from "@shared/api";

describe("HomePage", () => {
  it('shows "Backend: ok" when health client resolves ok', async () => {
    vi.spyOn(api, "fetchHealth").mockResolvedValueOnce({ status: "ok" });
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/Backend: ok/)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
  });

  it('shows "Backend: unreachable" when health client rejects', async () => {
    vi.spyOn(api, "fetchHealth").mockRejectedValueOnce(new Error("boom"));
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/Backend: unreachable/)).toBeInTheDocument();
    });
  });

  it("re-runs fetchHealth when Retry clicked, recovers to ok", async () => {
    const spy = vi
      .spyOn(api, "fetchHealth")
      .mockRejectedValueOnce(new Error("boom"))
      .mockResolvedValueOnce({ status: "ok" });
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/Backend: unreachable/)).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole("button", { name: /retry/i }));
    await waitFor(() => {
      expect(screen.getByText(/Backend: ok/)).toBeInTheDocument();
    });
    expect(spy).toHaveBeenCalledTimes(2);
  });
});
