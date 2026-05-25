import { z } from "zod";

export const FolderSchema = z.object({
  id: z.string().min(1),
  path: z.string().min(1),
  added_at: z.string().datetime(),
});
export type Folder = z.infer<typeof FolderSchema>;

export const ListFoldersResponseSchema = z.object({
  folders: z.array(FolderSchema),
  recoveryFailed: z.boolean(),
});
export type ListFoldersResponse = z.infer<typeof ListFoldersResponseSchema>;

export class FolderApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "FolderApiError";
  }
}

async function readDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return typeof body?.detail === "string" ? body.detail : res.statusText;
  } catch {
    return res.statusText;
  }
}

export async function listFolders(): Promise<ListFoldersResponse> {
  const res = await fetch("/api/folders");
  if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
  return ListFoldersResponseSchema.parse(await res.json());
}

export async function addFolder(input: { path: string }): Promise<Folder> {
  const res = await fetch("/api/folders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
  return FolderSchema.parse(await res.json());
}

export async function removeFolder(id: string): Promise<void> {
  const res = await fetch(`/api/folders/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new FolderApiError(res.status, await readDetail(res));
}
