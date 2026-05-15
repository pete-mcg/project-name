import { z } from "zod";

export const IndexingRunStatusSchema = z.object({
  id: z.string(),
  status: z.enum(["running", "succeeded", "failed"]),
  total: z.number().int().nonnegative(),
  processed: z.number().int().nonnegative(),
  skipped: z.number().int().nonnegative(),
  failed: z.number().int().nonnegative(),
  started_at: z.string(),
  finished_at: z.string().nullable(),
  error_reason: z.string().nullable(),
});
export type IndexingRunStatus = z.infer<typeof IndexingRunStatusSchema>;

export const AlreadyRunningResponseSchema = z.object({
  detail: z.string(),
  run_id: z.string(),
});
export type AlreadyRunningResponse = z.infer<typeof AlreadyRunningResponseSchema>;

export const DocumentCountResponseSchema = z.object({
  count: z.number().int().nonnegative(),
});
export type DocumentCountResponse = z.infer<typeof DocumentCountResponseSchema>;

export class IndexingApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "IndexingApiError";
  }
}

export class IndexingAlreadyRunningError extends IndexingApiError {
  constructor(
    status: number,
    detail: string,
    readonly runId: string,
  ) {
    super(status, detail);
    this.name = "IndexingAlreadyRunningError";
  }
}

async function readJson(res: Response): Promise<unknown> {
  if (res.status === 204) return null;
  return res.json();
}

async function readDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return typeof body?.detail === "string" ? body.detail : res.statusText;
  } catch {
    return res.statusText;
  }
}

export async function getCurrentIndexingRun(): Promise<IndexingRunStatus | null> {
  const res = await fetch("/api/indexing/runs/current");
  if (res.status === 204 || res.status === 404) return null;
  if (!res.ok) throw new IndexingApiError(res.status, await readDetail(res));
  return IndexingRunStatusSchema.parse(await readJson(res));
}

export async function getDocumentCount(): Promise<DocumentCountResponse> {
  const res = await fetch("/api/indexing/documents/count");
  if (!res.ok) throw new IndexingApiError(res.status, await readDetail(res));
  return DocumentCountResponseSchema.parse(await readJson(res));
}

export async function startIndexingRun(): Promise<IndexingRunStatus> {
  const res = await fetch("/api/indexing/runs", { method: "POST" });
  if (res.status === 409) {
    const body = AlreadyRunningResponseSchema.parse(await readJson(res));
    throw new IndexingAlreadyRunningError(res.status, body.detail, body.run_id);
  }
  if (!res.ok) throw new IndexingApiError(res.status, await readDetail(res));
  return IndexingRunStatusSchema.parse(await readJson(res));
}
