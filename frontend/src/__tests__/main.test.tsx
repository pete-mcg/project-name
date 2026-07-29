const { createRootMock, renderMock } = vi.hoisted(() => {
  const render = vi.fn();
  return {
    createRootMock: vi.fn(() => ({ render })),
    renderMock: render,
  };
});

vi.mock("react-dom/client", () => ({
  createRoot: createRootMock,
}));

beforeEach(() => {
  vi.resetModules();
  createRootMock.mockClear();
  renderMock.mockClear();
  document.body.replaceChildren();
});

describe("main", () => {
  it("root element exists -> starts the React application", async () => {
    const root = document.createElement("div");
    root.id = "root";
    document.body.append(root);

    await import("../main");

    expect(createRootMock).toHaveBeenCalledWith(root);
    expect(renderMock).toHaveBeenCalledOnce();
  });

  it("root element is missing -> reports the invalid document", async () => {
    await expect(import("../main")).rejects.toThrow("Root element is missing.");
    expect(createRootMock).not.toHaveBeenCalled();
  });
});
