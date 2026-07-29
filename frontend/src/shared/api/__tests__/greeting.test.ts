import { fetchGreeting } from "../greeting";

const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("fetchGreeting", () => {
  it("response is successful -> returns the validated greeting", async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ message: "Hello from the backend!" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(fetchGreeting()).resolves.toEqual({
      message: "Hello from the backend!",
    });
    expect(fetchMock).toHaveBeenCalledWith("/api/greeting");
  });

  it("response is not successful -> rejects the request", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 503 }));

    await expect(fetchGreeting()).rejects.toThrow("Greeting request failed with status 503.");
  });

  it("response payload is malformed -> rejects the payload", async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ message: 42 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(fetchGreeting()).rejects.toThrow();
  });
});
