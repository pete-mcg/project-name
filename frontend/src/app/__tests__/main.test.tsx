import { type Root } from "react-dom/client";

const { createRootMock, renderMock } = vi.hoisted(() => {
  const render = vi.fn<() => void>();
  return {
    createRootMock: vi.fn<() => Root>(() => ({ render, unmount: vi.fn<() => void>() })),
    renderMock: render,
  };
});

vi.mock(import("react-dom/client"), () => ({
  createRoot: createRootMock,
}));

function resetMainTest() {
  vi.resetModules();
  document.body.replaceChildren();
}

describe("main", () => {
  it("root element exists -> starts the React application", async () => {
    expect.hasAssertions();

    resetMainTest();
    const root = document.createElement("div");
    root.id = "root";
    document.body.append(root);

    await import("../main");

    expect(createRootMock).toHaveBeenCalledWith(root);
    expect(renderMock).toHaveBeenCalledOnce();
  });

  it("root element is missing -> reports the invalid document", async () => {
    expect.hasAssertions();

    resetMainTest();

    await expect(import("../main")).rejects.toThrow("Root element is missing.");
    expect(createRootMock).not.toHaveBeenCalled();
  });
});
