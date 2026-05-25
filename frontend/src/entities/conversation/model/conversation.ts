import type { ChatMessage } from "@entities/message/@x/conversation";
import type { ConversationDetail } from "@shared/api";

export function conversationDetailToChatMessages(detail: ConversationDetail): ChatMessage[] {
  return detail.messages.map((message) => {
    const chatMessage: ChatMessage = {
      id: message.id,
      role: message.role,
      content: message.content,
      status: message.status === "errored" ? "error" : message.status,
    };
    if (message.citations.length > 0) chatMessage.citations = message.citations;
    return chatMessage;
  });
}
