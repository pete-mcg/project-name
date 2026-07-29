import { render, screen } from "@testing-library/react";
import { App } from "@app/index";
import { fetchGreeting } from "@shared/api";

vi.mock("@shared/api", () => ({
  fetchGreeting: vi.fn(),
}));

describe("App", () => {
  it("greeting request is pending -> shows the loading state", () => {
    vi.mocked(fetchGreeting).mockReturnValue(new Promise(() => undefined));

    render(<App />);

    expect(screen.getByRole("heading", { name: "Project Name" })).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent("Loading greeting…");
  });

  it("greeting request succeeds -> renders the backend value", async () => {
    vi.mocked(fetchGreeting).mockResolvedValue({ message: "Hello from the backend!" });

    render(<App />);

    expect(await screen.findByText("Hello from the backend!")).toBeVisible();
  });

  it("greeting request fails -> renders the failure state", async () => {
    vi.mocked(fetchGreeting).mockRejectedValue(new Error("backend unavailable"));

    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Unable to load greeting.");
  });
});
