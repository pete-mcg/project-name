import { z } from "zod";

export const LlmStatusResponseSchema = z.object({
  reachable: z.boolean(),
  models: z.array(z.string()),
  start_command: z.string(),
  error: z.string().nullable().optional().default(null),
});
export type LlmStatusResponse = z.infer<typeof LlmStatusResponseSchema>;

export class LlmStatusApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "LlmStatusApiError";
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

export async function fetchLlmStatus(): Promise<LlmStatusResponse> {
  const res = await fetch("/api/llm/status");
  if (!res.ok) throw new LlmStatusApiError(res.status, await readDetail(res));
  return LlmStatusResponseSchema.parse(await res.json());
}
