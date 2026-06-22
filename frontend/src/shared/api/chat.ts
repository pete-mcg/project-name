import { z } from "zod";
import { readApiError } from "./error";

export const ChatHistoryMessageSchema = z.object({
  role: z.enum(["user", "assistant"]),
  content: z.string(),
});
export type ChatHistoryMessage = z.infer<typeof ChatHistoryMessageSchema>;

export const ChatMessageRequestSchema = z.object({
  conversationId: z.string().nullable().optional().default(null),
  question: z.string(),
  history: z.array(ChatHistoryMessageSchema).optional().default([]),
});
export type ChatMessageRequest = z.infer<typeof ChatMessageRequestSchema>;
export type ChatMessageRequestInput = z.input<typeof ChatMessageRequestSchema>;

export const ChatTokenEventPayloadSchema = z.object({
  messageId: z.string(),
  token: z.string(),
  conversationId: z.string().nullable().optional(),
});
export type ChatTokenEventPayload = z.infer<typeof ChatTokenEventPayloadSchema>;

export const ChatCitationEventPayloadSchema = z.object({
  messageId: z.string(),
  sourceFilename: z.string(),
  snippet: z.string(),
  sourcePath: z.string(),
  chunkId: z.string(),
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
  messageId: z.string(),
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

type FrameLine = {
  field: string;
  value: string;
};

function splitFrameLine(line: string): FrameLine {
  const separator = line.indexOf(":");
  if (separator === -1) return { field: line, value: "" };
  const rawValue = line.slice(separator + 1);
  return {
    field: line.slice(0, separator),
    value: rawValue.startsWith(" ") ? rawValue.slice(1) : rawValue,
  };
}

function parseFrameLine(line: string): FrameLine | null {
  if (line === "" || line.startsWith(":")) return null;
  return splitFrameLine(line);
}

function applyFrameLine(
  frameLine: FrameLine,
  currentEventName: string | null,
  dataLines: string[],
) {
  if (frameLine.field === "data") dataLines.push(frameLine.value);
  return frameLine.field === "event" ? frameLine.value : currentEventName;
}

function parseFrame(frame: string): { eventName: string | null; data: string } {
  const dataLines: string[] = [];
  let eventName: string | null = null;

  for (const line of frame.split(/\r?\n/)) {
    const frameLine = parseFrameLine(line);
    if (frameLine) eventName = applyFrameLine(frameLine, eventName, dataLines);
  }

  return { eventName, data: dataLines.join("\n") };
}

function emitFrame(frame: string, handlers: ChatStreamHandlers) {
  const { eventName, data } = parseFrame(frame);
  if (!isStreamEventType(eventName) || data.length === 0) return;
  const payload = streamEventSchemas[eventName].parse(JSON.parse(data));
  handlers.onEvent({ type: eventName, payload } as ChatStreamEvent);
}

function createChatRequestInit(
  request: ChatMessageRequestInput,
  options: SendChatMessageOptions,
): RequestInit {
  const init: RequestInit = {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ChatMessageRequestSchema.parse(request)),
  };
  if (options.signal) init.signal = options.signal;
  return init;
}

async function throwIfChatError(res: Response) {
  if (!res.ok) {
    const error = await readApiError(res);
    throw new ChatApiError(res.status, error.code, error.detail);
  }
}

function emitFrames(frames: string[], handlers: ChatStreamHandlers) {
  for (const frame of frames) emitFrame(frame, handlers);
}

function emitBufferedFrame(buffer: string, handlers: ChatStreamHandlers) {
  if (buffer.trim().length > 0) emitFrame(buffer, handlers);
}

function nextStreamBuffer(buffer: string, handlers: ChatStreamHandlers) {
  const normalized = buffer.replace(/\r\n/g, "\n");
  const frames = normalized.split("\n\n");
  emitFrames(frames.slice(0, -1), handlers);
  return frames.at(-1) ?? "";
}

async function readChatStream(res: Response, handlers: ChatStreamHandlers) {
  if (!res.body) return;
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    buffer = nextStreamBuffer(buffer, handlers);
    if (done) break;
  }
  emitBufferedFrame(buffer, handlers);
}

export async function sendChatMessage(
  request: ChatMessageRequestInput,
  handlers: ChatStreamHandlers,
  options: SendChatMessageOptions = {},
): Promise<void> {
  const res = await fetch("/api/chat/messages", createChatRequestInit(request, options));
  await throwIfChatError(res);
  await readChatStream(res, handlers);
}

export async function stopChatMessage(messageId: string): Promise<void> {
  const res = await fetch(`/api/chat/messages/${encodeURIComponent(messageId)}/stop`, {
    method: "POST",
  });
  if (res.status === 204) return;
  if (!res.ok) {
    const error = await readApiError(res);
    throw new ChatApiError(res.status, error.code, error.detail);
  }
}
