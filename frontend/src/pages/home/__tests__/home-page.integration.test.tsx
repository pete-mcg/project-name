import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, it, expect, vi } from "vitest";
import { HomePage } from "../ui/home-page";
import * as api from "@shared/api";

describe("HomePage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('health client resolves ok -> shows "Backend: ok"', async () => {
    vi.spyOn(api, "fetchHealth").mockResolvedValueOnce({ status: "ok" });
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/Backend: ok/)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
  });

  it('health client rejects -> shows "Backend: unreachable"', async () => {
    vi.spyOn(api, "fetchHealth").mockRejectedValueOnce(new Error("boom"));
    render(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/Backend: unreachable/)).toBeInTheDocument();
    });
  });

  it("Retry clicked, recovers to ok -> re-runs fetchHealth", async () => {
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
