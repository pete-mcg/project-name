import { describe, expect, it } from "vitest";
import { CitationSchema } from "../model/citation";

describe("CitationSchema", () => {
  it("parses a valid citation payload", () => {
    const parsed = CitationSchema.parse({
      source_filename: "guide.md",
      snippet: "answer text",
      source_path: "/docs/guide.md",
      chunk_id: "c1",
      ordinal: 0,
    });
    expect(parsed.source_filename).toBe("guide.md");
    expect(parsed.ordinal).toBe(0);
  });

  it("accepts null ordinal", () => {
    const parsed = CitationSchema.parse({
      source_filename: "guide.md",
      snippet: "",
      source_path: "/docs/guide.md",
      chunk_id: "c1",
      ordinal: null,
    });
    expect(parsed.ordinal).toBeNull();
  });

  it("rejects missing source_filename", () => {
    expect(() =>
      CitationSchema.parse({
        snippet: "x",
        source_path: "/p",
        chunk_id: "c",
        ordinal: 0,
      }),
    ).toThrow();
  });

  it("rejects empty source_filename", () => {
    expect(() =>
      CitationSchema.parse({
        source_filename: "",
        snippet: "x",
        source_path: "/p",
        chunk_id: "c",
        ordinal: 0,
      }),
    ).toThrow();
  });
});
