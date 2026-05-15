import { z } from "zod";

export const ChatHistoryMessageSchema = z.object({
  role: z.enum(["user", "assistant"]),
  content: z.string(),
});
export type ChatHistoryMessage = z.infer<typeof ChatHistoryMessageSchema>;

export const ChatMessageRequestSchema = z.object({
  conversation_id: z.string().nullable().optional().default(null),
  question: z.string(),
  history: z.array(ChatHistoryMessageSchema).optional().default([]),
});
export type ChatMessageRequest = z.infer<typeof ChatMessageRequestSchema>;

export const ChatTokenEventPayloadSchema = z.object({
  message_id: z.string(),
  token: z.string(),
});
export type ChatTokenEventPayload = z.infer<typeof ChatTokenEventPayloadSchema>;

export const ChatCitationEventPayloadSchema = z.object({
  message_id: z.string(),
  source_filename: z.string(),
  snippet: z.string(),
  source_path: z.string(),
  chunk_id: z.string(),
  ordinal: z.number().int().nullable(),
});
export type ChatCitationEventPayload = z.infer<typeof ChatCitationEventPayloadSchema>;

export const ChatErrorEventPayloadSchema = z.object({
  code: z.string(),
  message: z.string(),
  recoverable: z.boolean(),
  hint: z.string().nullable().optional().default(null),
});
export type ChatErrorEventPayload = z.infer<typeof ChatErrorEventPayloadSchema>;

export const ChatDoneEventPayloadSchema = z.object({
  message_id: z.string(),
  status: z.enum(["complete", "stopped"]),
});
export type ChatDoneEventPayload = z.infer<typeof ChatDoneEventPayloadSchema>;
