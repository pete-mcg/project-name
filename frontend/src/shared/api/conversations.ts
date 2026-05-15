import { z } from "zod";

export const conversationSummarySchema = z.object({
  id: z.string(),
  title: z.string(),
  last_message_at: z.string(),
});
export type ConversationSummary = z.infer<typeof conversationSummarySchema>;

export const conversationCitationSchema = z.object({
  source_filename: z.string(),
  snippet: z.string(),
  source_path: z.string(),
  chunk_id: z.string(),
  ordinal: z.number().int().nullable(),
});
export type ConversationCitation = z.infer<typeof conversationCitationSchema>;

export const conversationMessageSchema = z.object({
  id: z.string(),
  role: z.enum(["user", "assistant"]),
  content: z.string(),
  created_at: z.string(),
  status: z.enum(["complete", "stopped", "errored"]),
  citations: z.array(conversationCitationSchema).default([]),
});
export type ConversationMessage = z.infer<typeof conversationMessageSchema>;

export const conversationDetailSchema = z.object({
  id: z.string(),
  created_at: z.string(),
  last_message_at: z.string(),
  messages: z.array(conversationMessageSchema),
});
export type ConversationDetail = z.infer<typeof conversationDetailSchema>;

export class ConversationApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string | undefined,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "ConversationApiError";
  }
}

async function readJson(res: Response): Promise<unknown> {
  if (res.status === 204) return null;
  return res.json();
}

async function readError(res: Response): Promise<{ code?: string; detail: string }> {
  try {
    const body = await res.json();
    const detail = body?.detail;
    if (typeof detail === "string") return { detail };
    if (detail && typeof detail === "object") {
      const code = typeof detail.code === "string" ? detail.code : undefined;
      const message = typeof detail.message === "string" ? detail.message : res.statusText;
      return { code, detail: message };
    }
  } catch {
    // Fall through to status text.
  }
  return { detail: res.statusText };
}

export async function listConversations(): Promise<ConversationSummary[]> {
  const res = await fetch("/api/conversations");
  if (!res.ok) {
    const error = await readError(res);
    throw new ConversationApiError(res.status, error.code, error.detail);
  }
  return z.array(conversationSummarySchema).parse(await readJson(res));
}

export async function getConversation(id: string): Promise<ConversationDetail> {
  const res = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
  if (!res.ok) {
    const error = await readError(res);
    throw new ConversationApiError(res.status, error.code, error.detail);
  }
  return conversationDetailSchema.parse(await readJson(res));
}

export async function deleteConversation(id: string): Promise<void> {
  const res = await fetch(`/api/conversations/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (res.status === 204) return;
  if (!res.ok) {
    const error = await readError(res);
    throw new ConversationApiError(res.status, error.code, error.detail);
  }
}
