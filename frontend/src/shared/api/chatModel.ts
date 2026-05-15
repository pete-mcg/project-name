import { z } from "zod";

export const ChatModelResponseSchema = z.object({ name: z.string() });
export const ChatModelUpdateRequestSchema = z.object({ name: z.string() });
export const AvailableChatModelsResponseSchema = z.object({
  reachable: z.boolean(),
  models: z.array(z.string()),
  start_command: z.string(),
});

export type ChatModelResponse = z.infer<typeof ChatModelResponseSchema>;
export type AvailableChatModelsResponse = z.infer<typeof AvailableChatModelsResponseSchema>;

export class ChatModelApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
    readonly code?: string,
  ) {
    super(detail);
    this.name = "ChatModelApiError";
  }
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

export async function getChatModel(): Promise<ChatModelResponse> {
  const res = await fetch("/api/settings/chat-model");
  if (!res.ok) {
    const error = await readError(res);
    throw new ChatModelApiError(res.status, error.detail, error.code);
  }
  return ChatModelResponseSchema.parse(await res.json());
}

export async function updateChatModel(name: string): Promise<ChatModelResponse> {
  const res = await fetch("/api/settings/chat-model", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ChatModelUpdateRequestSchema.parse({ name })),
  });
  if (!res.ok) {
    const error = await readError(res);
    throw new ChatModelApiError(res.status, error.detail, error.code);
  }
  return ChatModelResponseSchema.parse(await res.json());
}

export async function getAvailableChatModels(): Promise<AvailableChatModelsResponse> {
  const res = await fetch("/api/settings/chat-model/available");
  if (!res.ok) {
    const error = await readError(res);
    throw new ChatModelApiError(res.status, error.detail, error.code);
  }
  return AvailableChatModelsResponseSchema.parse(await res.json());
}
