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
export type ChatMessageRequestInput = z.input<typeof ChatMessageRequestSchema>;

export const ChatTokenEventPayloadSchema = z.object({
  message_id: z.string(),
  token: z.string(),
  conversation_id: z.string().nullable().optional().default(null),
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

export const ChatWarningEventPayloadSchema = z.object({
  code: z.string(),
  message: z.string(),
});
export type ChatWarningEventPayload = z.infer<typeof ChatWarningEventPayloadSchema>;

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

export type ChatStreamEvent =
  | { type: "token"; payload: ChatTokenEventPayload }
  | { type: "citation"; payload: ChatCitationEventPayload }
  | { type: "warning"; payload: ChatWarningEventPayload }
  | { type: "error"; payload: ChatErrorEventPayload }
  | { type: "done"; payload: ChatDoneEventPayload };

export class ChatApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string | undefined,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "ChatApiError";
  }
}

type ChatStreamHandlers = {
  onEvent: (event: ChatStreamEvent) => void;
};

type SendChatMessageOptions = {
  signal?: AbortSignal;
};

const streamEventSchemas = {
  token: ChatTokenEventPayloadSchema,
  citation: ChatCitationEventPayloadSchema,
  warning: ChatWarningEventPayloadSchema,
  error: ChatErrorEventPayloadSchema,
  done: ChatDoneEventPayloadSchema,
} as const;

type StreamEventType = keyof typeof streamEventSchemas;

function isStreamEventType(value: string | null): value is StreamEventType {
  return value !== null && value in streamEventSchemas;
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

function parseFrame(frame: string): { eventName: string | null; data: string } {
  let eventName: string | null = null;
  const dataLines: string[] = [];

  for (const line of frame.split(/\r?\n/)) {
    if (line === "" || line.startsWith(":")) continue;
    const separator = line.indexOf(":");
    const field = separator === -1 ? line : line.slice(0, separator);
    const rawValue = separator === -1 ? "" : line.slice(separator + 1);
    const value = rawValue.startsWith(" ") ? rawValue.slice(1) : rawValue;
    if (field === "event") eventName = value;
    if (field === "data") dataLines.push(value);
  }

  return { eventName, data: dataLines.join("\n") };
}

function emitFrame(frame: string, handlers: ChatStreamHandlers) {
  const { eventName, data } = parseFrame(frame);
  if (!isStreamEventType(eventName) || data.length === 0) return;
  const payload = streamEventSchemas[eventName].parse(JSON.parse(data));
  handlers.onEvent({ type: eventName, payload } as ChatStreamEvent);
}

export async function sendChatMessage(
  request: ChatMessageRequestInput,
  handlers: ChatStreamHandlers,
  options: SendChatMessageOptions = {},
): Promise<void> {
  const init: RequestInit = {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ChatMessageRequestSchema.parse(request)),
  };
  if (options.signal) init.signal = options.signal;
  const res = await fetch("/api/chat/messages", init);

  if (!res.ok) {
    const error = await readError(res);
    throw new ChatApiError(res.status, error.code, error.detail);
  }
  if (!res.body) return;

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const normalized = buffer.replace(/\r\n/g, "\n");
    const frames = normalized.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) emitFrame(frame, handlers);
    if (done) break;
  }
  if (buffer.trim().length > 0) emitFrame(buffer, handlers);
}

export async function stopChatMessage(messageId: string): Promise<void> {
  const res = await fetch(`/api/chat/messages/${encodeURIComponent(messageId)}/stop`, {
    method: "POST",
  });
  if (res.status === 204) return;
  if (!res.ok) {
    const error = await readError(res);
    throw new ChatApiError(res.status, error.code, error.detail);
  }
}
