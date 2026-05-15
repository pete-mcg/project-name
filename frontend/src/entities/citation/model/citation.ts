import { z } from "zod";

export const CitationSchema = z.object({
  source_filename: z.string().min(1),
  snippet: z.string(),
  source_path: z.string(),
  chunk_id: z.string(),
  ordinal: z.number().int().nullable(),
});
export type Citation = z.infer<typeof CitationSchema>;
