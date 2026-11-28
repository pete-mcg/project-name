import { render, screen } from "@testing-library/react";
import { App } from "../app";

function MockHomePage() {
  return <div>Home page</div>;
}

vi.mock(import("@/pages/home"), () => ({
  // eslint-disable-next-line @typescript-eslint/naming-convention -- why: Mocked module exports the PascalCase React component `HomePage`.
  HomePage: MockHomePage,
}));

describe("App", () => {
  it("application mounts -> renders the home page", () => {
    expect.hasAssertions();

    render(<App />);

    expect(screen.getByText("Home page")).toBeVisible();
  });
});
