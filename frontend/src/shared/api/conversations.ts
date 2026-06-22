import { z } from "zod";
import { readApiError } from "./error";

export const conversationSummarySchema = z.object({
  id: z.string(),
  title: z.string(),
  lastMessageAt: z.string(),
});
export type ConversationSummary = z.infer<typeof conversationSummarySchema>;

export const conversationCitationSchema = z.object({
  sourceFilename: z.string(),
  snippet: z.string(),
  sourcePath: z.string(),
  chunkId: z.string(),
  ordinal: z.number().int().nullable(),
});
export type ConversationCitation = z.infer<typeof conversationCitationSchema>;

export const conversationMessageSchema = z.object({
  id: z.string(),
  role: z.enum(["user", "assistant"]),
  content: z.string(),
  createdAt: z.string(),
  status: z.enum(["complete", "stopped", "errored"]),
  citations: z.array(conversationCitationSchema).default([]),
});
export type ConversationMessage = z.infer<typeof conversationMessageSchema>;

export const conversationDetailSchema = z.object({
  id: z.string(),
  createdAt: z.string(),
  lastMessageAt: z.string(),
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

export async function listConversations(): Promise<ConversationSummary[]> {
  const res = await fetch("/api/conversations");
  if (!res.ok) {
    const error = await readApiError(res);
    throw new ConversationApiError(res.status, error.code, error.detail);
  }
  return z.array(conversationSummarySchema).parse(await readJson(res));
}

export async function getConversation(id: string): Promise<ConversationDetail> {
  const res = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
  if (!res.ok) {
    const error = await readApiError(res);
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
    const error = await readApiError(res);
    throw new ConversationApiError(res.status, error.code, error.detail);
  }
}
