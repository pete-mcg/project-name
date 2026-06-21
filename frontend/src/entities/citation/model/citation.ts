import { z } from "zod";

export const CitationSchema = z.object({
  sourceFilename: z.string().min(1),
  snippet: z.string(),
  sourcePath: z.string(),
  chunkId: z.string(),
  ordinal: z.number().int().nullable(),
});
export type Citation = z.infer<typeof CitationSchema>;
