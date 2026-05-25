import type { Citation } from "@entities/citation/@x/message";

export type ChatRole = "user" | "assistant";

export type ChatMessageStatus = "complete" | "streaming" | "stopped" | "error";

export type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
  status: ChatMessageStatus;
  error?: string;
  errorCode?: string;
  errorHint?: string | null;
  citations?: Citation[];
};
