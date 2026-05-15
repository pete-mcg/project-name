import { z } from "zod";

export const FolderSchema = z.object({
  id: z.string().min(1),
  path: z.string().min(1),
  added_at: z.string().datetime(),
});
export type Folder = z.infer<typeof FolderSchema>;
