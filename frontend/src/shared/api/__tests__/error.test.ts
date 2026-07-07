import { describe, expect, it } from "vitest";
import { readApiError } from "../error";

describe("readApiError", () => {
  it("string detail -> returns detail text", async () => {
    const error = await readApiError(Response.json({ detail: "Plain failure" }, { status: 400 }));

    expect(error).toEqual({ detail: "Plain failure" });
  });

  it("structured detail with code and message -> returns code and message", async () => {
    const error = await readApiError(
      Response.json({ detail: { code: "bad_request", message: "Bad request" } }, { status: 400 }),
    );

    expect(error).toEqual({ code: "bad_request", detail: "Bad request" });
  });

  it("structured detail without message -> falls back to status text", async () => {
    const error = await readApiError(
      new Response(JSON.stringify({ detail: { code: "missing" } }), {
        status: 500,
        statusText: "Server Error",
      }),
    );

    expect(error).toEqual({ code: "missing", detail: "Server Error" });
  });

  it("non-object body -> falls back to status text", async () => {
    const error = await readApiError(
      new Response(JSON.stringify("failure"), { status: 502, statusText: "Bad Gateway" }),
    );

    expect(error).toEqual({ detail: "Bad Gateway" });
  });

  it("non-object detail -> falls back to status text", async () => {
    const error = await readApiError(
      new Response(JSON.stringify({ detail: 123 }), { status: 418, statusText: "Teapot" }),
    );

    expect(error).toEqual({ detail: "Teapot" });
  });

  it("invalid JSON -> falls back to status text", async () => {
    const error = await readApiError(
      new Response("{", { status: 500, statusText: "Invalid JSON" }),
    );

    expect(error).toEqual({ detail: "Invalid JSON" });
  });
});
