import { fireEvent, render, screen } from "@testing-library/react";
import { HomePage } from "../home-page";
import { fetchGreeting } from "../../api/fetch-greeting";

vi.mock(import("../../api/fetch-greeting"), () => ({
  fetchGreeting: vi.fn<typeof fetchGreeting>(),
}));

describe("HomePage", () => {
  it("greeting request is pending -> shows the loading state", () => {
    expect.hasAssertions();

    vi.mocked(fetchGreeting).mockReturnValue(new Promise(() => undefined));

    render(<HomePage />);

    expect(screen.getByRole("heading", { name: "Project Name" })).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent("Loading greeting…");
    expect(screen.getByRole("button", { name: "Refresh greeting" })).toBeDisabled();
  });

  it("greeting request succeeds -> renders the backend value", async () => {
    expect.hasAssertions();

    vi.mocked(fetchGreeting).mockResolvedValue({ message: "Hello from the backend!" });

    render(<HomePage />);

    await expect(screen.findByText("Hello from the backend!")).resolves.toBeVisible();
  });

  it("greeting request fails -> renders the failure state", async () => {
    expect.hasAssertions();

    vi.mocked(fetchGreeting).mockRejectedValue(new Error("backend unavailable"));

    render(<HomePage />);

    await expect(screen.findByRole("alert")).resolves.toHaveTextContent("Unable to load greeting.");
  });

  it("user clicks refresh -> requests and renders the updated greeting", async () => {
    expect.hasAssertions();

    vi.mocked(fetchGreeting)
      .mockResolvedValueOnce({ message: "Hello from the backend!" })
      .mockResolvedValueOnce({ message: "Hello again!" });

    render(<HomePage />);

    await expect(screen.findByText("Hello from the backend!")).resolves.toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: "Refresh greeting" }));

    await expect(screen.findByText("Hello again!")).resolves.toBeVisible();
  });
});
