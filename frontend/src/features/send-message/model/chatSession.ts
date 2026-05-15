import { useCallback, useMemo, useState } from "react";
import type { ChatMessage } from "@entities/message";
import {
  ChatApiError,
  sendChatMessage,
  stopChatMessage,
  type ChatHistoryMessage,
  type ChatStreamEvent,
} from "@shared/api";

type ChatSessionState = {
  messages: ChatMessage[];
  activeMessageId: string | null;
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
  | { type: "request-failed"; assistantMessageId: string; message: string };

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

  if (action.type === "request-failed") {
    return {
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
    return replaceActiveAssistant(state, (message) => ({
      ...message,
      id: event.payload.message_id,
      content: message.content + event.payload.token,
    }));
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
      activeMessageId: null,
      messages: state.messages.map((message) =>
        message.role === "assistant" && message.status === "streaming"
          ? { ...message, status: "error", error: event.payload.message }
          : message,
      ),
    };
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

export function useChatSession() {
  const [state, setState] = useState<ChatSessionState>({ messages: [], activeMessageId: null });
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
          { question: trimmed, history },
          {
            onEvent: (event) => {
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
    [isStreaming, state.messages],
  );

  const stop = useCallback(async () => {
    if (!state.activeMessageId) return;
    await stopChatMessage(state.activeMessageId);
  }, [state.activeMessageId]);

  return {
    messages: state.messages,
    input,
    setInput,
    isStreaming,
    activeMessageId: state.activeMessageId,
    submit,
    stop,
  };
}
