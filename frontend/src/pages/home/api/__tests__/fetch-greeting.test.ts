import { fetchGreeting } from "../fetch-greeting";
import { z } from "zod";

function stubFetch(response: Response) {
  const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(response);
  vi.stubGlobal("fetch", fetchMock);
  onTestFinished(() => {
    vi.unstubAllGlobals();
  });
  return fetchMock;
}

describe("fetchGreeting", () => {
  it("response is successful -> returns the validated greeting", async () => {
    expect.hasAssertions();

    const fetchMock = stubFetch(Response.json({ message: "Hello from the backend!" }));

    await expect(fetchGreeting()).resolves.toStrictEqual({
      message: "Hello from the backend!",
    });
    expect(fetchMock).toHaveBeenCalledWith("/api/greeting");
  });

  it("response is not successful -> rejects the request", async () => {
    expect.hasAssertions();

    stubFetch(new Response(undefined, { status: 503 }));

    await expect(fetchGreeting()).rejects.toThrow("Greeting request failed with status 503.");
  });

  it("response payload is malformed -> rejects the payload", async () => {
    expect.hasAssertions();

    stubFetch(Response.json({ message: 42 }));

    await expect(fetchGreeting()).rejects.toThrow(z.ZodError);
  });
});
