import { describe, expect, it } from "vitest";
import { CitationSchema } from "../model/citation";

describe("CitationSchema", () => {
  it("parses a valid citation payload", () => {
    const parsed = CitationSchema.parse({
      sourceFilename: "guide.md",
      snippet: "answer text",
      sourcePath: "/docs/guide.md",
      chunkId: "c1",
      ordinal: 0,
    });
    expect(parsed.sourceFilename).toBe("guide.md");
    expect(parsed.ordinal).toBe(0);
  });

  it("accepts null ordinal", () => {
    const parsed = CitationSchema.parse({
      sourceFilename: "guide.md",
      snippet: "",
      sourcePath: "/docs/guide.md",
      chunkId: "c1",
      ordinal: null,
    });
    expect(parsed.ordinal).toBeNull();
  });

  it("rejects missing sourceFilename", () => {
    expect(() =>
      CitationSchema.parse({
        snippet: "x",
        sourcePath: "/p",
        chunkId: "c",
        ordinal: 0,
      }),
    ).toThrow();
  });

  it("rejects empty sourceFilename", () => {
    expect(() =>
      CitationSchema.parse({
        sourceFilename: "",
        snippet: "x",
        sourcePath: "/p",
        chunkId: "c",
        ordinal: 0,
      }),
    ).toThrow();
  });
});
