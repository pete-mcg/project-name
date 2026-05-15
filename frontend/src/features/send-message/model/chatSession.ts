import { useCallback, useMemo, useState } from "react";
import { conversationDetailToChatMessages } from "@entities/conversation";
import type { ChatMessage } from "@entities/message";
import {
  ChatApiError,
  sendChatMessage,
  stopChatMessage,
  type ChatHistoryMessage,
  type ChatStreamEvent,
  type ConversationDetail,
} from "@shared/api";

type ChatSessionState = {
  messages: ChatMessage[];
  activeMessageId: string | null;
  conversationId: string | null;
  savingUnavailable: boolean;
};

type SubmitAction = {
  type: "submit";
  question: string;
  userMessageId: string;
  assistantMessageId: string;
};

type StreamAction =
  | SubmitAction
  | { type: "stream-event"; event: ChatStreamEvent }
  | { type: "request-failed"; assistantMessageId: string; message: string }
  | { type: "load-conversation"; conversationId: string; messages: ChatMessage[] }
  | { type: "start-new-chat" };

function replaceActiveAssistant(
  state: ChatSessionState,
  updater: (message: ChatMessage) => ChatMessage,
): ChatSessionState {
  return {
    ...state,
    messages: state.messages.map((message) =>
      message.role === "assistant" && message.status === "streaming" ? updater(message) : message,
    ),
  };
}

export function chatSessionReducer(
  state: ChatSessionState,
  action: StreamAction,
): ChatSessionState {
  if (action.type === "submit") {
    return {
      activeMessageId: null,
      conversationId: state.conversationId,
      savingUnavailable: state.savingUnavailable,
      messages: [
        ...state.messages,
        {
          id: action.userMessageId,
          role: "user",
          content: action.question,
          status: "complete",
        },
        {
          id: action.assistantMessageId,
          role: "assistant",
          content: "",
          status: "streaming",
        },
      ],
    };
  }

  if (action.type === "load-conversation") {
    return {
      messages: action.messages,
      activeMessageId: null,
      conversationId: action.conversationId,
      savingUnavailable: state.savingUnavailable,
    };
  }

  if (action.type === "start-new-chat") {
    return {
      messages: [],
      activeMessageId: null,
      conversationId: null,
      savingUnavailable: state.savingUnavailable,
    };
  }

  if (action.type === "request-failed") {
    return {
      ...state,
      activeMessageId: null,
      messages: state.messages.map((message) =>
        message.id === action.assistantMessageId
          ? { ...message, status: "error", error: action.message }
          : message,
      ),
    };
  }

  const { event } = action;
  if (event.type === "token") {
    return {
      ...replaceActiveAssistant(state, (message) => ({
        ...message,
        id: event.payload.message_id,
        content: message.content + event.payload.token,
      })),
      conversationId: event.payload.conversation_id ?? state.conversationId,
    };
  }
  if (event.type === "citation") {
    const { message_id, ...rest } = event.payload;
    return {
      ...state,
      messages: state.messages.map((message) =>
        message.id === message_id && message.role === "assistant"
          ? { ...message, citations: [...(message.citations ?? []), rest] }
          : message,
      ),
    };
  }
  if (event.type === "done") {
    return {
      ...state,
      activeMessageId: null,
      messages: state.messages.map((message) =>
        message.id === event.payload.message_id
          ? { ...message, status: event.payload.status === "stopped" ? "stopped" : "complete" }
          : message,
      ),
    };
  }
  if (event.type === "error") {
    return {
      ...state,
      activeMessageId: null,
      messages: state.messages.map((message) =>
        message.role === "assistant" && message.status === "streaming"
          ? {
              ...message,
              status: "error",
              error: event.payload.message,
              errorCode: event.payload.code,
              errorHint: event.payload.hint ?? null,
            }
          : message,
      ),
    };
  }
  if (event.type === "warning" && event.payload.code === "saving_unavailable") {
    return { ...state, savingUnavailable: true };
  }
  return state;
}

function createLocalId(prefix: string) {
  return `${prefix}-${globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2)}`;
}

function buildHistory(messages: ChatMessage[]): ChatHistoryMessage[] {
  return messages
    .filter((message) => message.status !== "streaming")
    .filter((message) => message.content.trim().length > 0)
    .map((message) => ({
      role: message.role,
      content: message.content,
    }));
}

function failureMessage(error: unknown) {
  if (error instanceof ChatApiError) return error.detail;
  return "Message could not be sent.";
}

export type UseChatSessionOptions = {
  onOllamaUnreachable?: (hint: string) => void;
};

export function useChatSession(options: UseChatSessionOptions = {}) {
  const { onOllamaUnreachable } = options;
  const [state, setState] = useState<ChatSessionState>({
    messages: [],
    activeMessageId: null,
    conversationId: null,
    savingUnavailable: false,
  });
  const [input, setInput] = useState("");
  const isStreaming = useMemo(
    () => state.messages.some((message) => message.status === "streaming"),
    [state.messages],
  );

  const submit = useCallback(
    async (question: string) => {
      const trimmed = question.trim();
      if (!trimmed || isStreaming) return;
      const userMessageId = createLocalId("user");
      const assistantMessageId = createLocalId("assistant");
      const history = buildHistory(state.messages);
      setState((current) =>
        chatSessionReducer(current, {
          type: "submit",
          question: trimmed,
          userMessageId,
          assistantMessageId,
        }),
      );
      setInput("");

      try {
        await sendChatMessage(
          { question: trimmed, history, conversation_id: state.conversationId },
          {
            onEvent: (event) => {
              if (event.type === "error" && event.payload.code === "ollama_unreachable") {
                onOllamaUnreachable?.(event.payload.hint ?? "ollama serve");
              }
              if (event.type === "token") {
                setState((current) => ({
                  ...chatSessionReducer(current, { type: "stream-event", event }),
                  activeMessageId: event.payload.message_id,
                }));
                return;
              }
              setState((current) => chatSessionReducer(current, { type: "stream-event", event }));
            },
          },
        );
      } catch (error) {
        setState((current) =>
          chatSessionReducer(current, {
            type: "request-failed",
            assistantMessageId,
            message: failureMessage(error),
          }),
        );
      }
    },
    [isStreaming, state.conversationId, state.messages, onOllamaUnreachable],
  );

  const loadConversation = useCallback((detail: ConversationDetail) => {
    setState((current) =>
      chatSessionReducer(current, {
        type: "load-conversation",
        conversationId: detail.id,
        messages: conversationDetailToChatMessages(detail),
      }),
    );
    setInput("");
  }, []);

  const stop = useCallback(async () => {
    if (!state.activeMessageId) return;
    await stopChatMessage(state.activeMessageId);
  }, [state.activeMessageId]);

  const startNewChat = useCallback(async () => {
    const messageIdToStop = state.activeMessageId;
    if (messageIdToStop) {
      await stopChatMessage(messageIdToStop);
    }
    setState((current) => chatSessionReducer(current, { type: "start-new-chat" }));
    setInput("");
  }, [state.activeMessageId]);

  return {
    messages: state.messages,
    input,
    setInput,
    isStreaming,
    activeMessageId: state.activeMessageId,
    conversationId: state.conversationId,
    savingUnavailable: state.savingUnavailable,
    loadConversation,
    submit,
    stop,
    startNewChat,
  };
}
