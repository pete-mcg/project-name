import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { StopGenerationButton } from "../ui/stop-generation-button";

describe("StopGenerationButton", () => {
  it("not visible -> is absent", () => {
    render(<StopGenerationButton visible={false} onStop={() => {}} />);
    expect(screen.queryByRole("button", { name: /stop/i })).not.toBeInTheDocument();
  });

  it("visible while streaming -> is visible while streaming", () => {
    render(<StopGenerationButton visible={true} onStop={() => {}} />);
    expect(screen.getByRole("button", { name: /stop/i })).toBeInTheDocument();
  });

  it("click -> calls onStop", async () => {
    const onStop = vi.fn();
    render(<StopGenerationButton visible={true} onStop={onStop} />);
    await userEvent.click(screen.getByRole("button", { name: /stop/i }));
    expect(onStop).toHaveBeenCalledTimes(1);
  });
});
