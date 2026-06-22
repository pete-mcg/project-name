import { useCallback, useMemo, useState, type Dispatch, type SetStateAction } from "react";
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

function submitMessage(state: ChatSessionState, action: SubmitAction): ChatSessionState {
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

function loadConversationState(
  state: ChatSessionState,
  action: Extract<StreamAction, { type: "load-conversation" }>,
): ChatSessionState {
  return {
    messages: action.messages,
    activeMessageId: null,
    conversationId: action.conversationId,
    savingUnavailable: state.savingUnavailable,
  };
}

function startNewChatState(state: ChatSessionState): ChatSessionState {
  return {
    messages: [],
    activeMessageId: null,
    conversationId: null,
    savingUnavailable: state.savingUnavailable,
  };
}

function failRequest(
  state: ChatSessionState,
  action: Extract<StreamAction, { type: "request-failed" }>,
): ChatSessionState {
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

function applyTokenEvent(
  state: ChatSessionState,
  event: Extract<ChatStreamEvent, { type: "token" }>,
): ChatSessionState {
  return {
    ...replaceActiveAssistant(state, (message) => ({
      ...message,
      id: event.payload.messageId,
      content: message.content + event.payload.token,
    })),
    conversationId: event.payload.conversationId ?? state.conversationId,
  };
}

function applyCitationEvent(
  state: ChatSessionState,
  event: Extract<ChatStreamEvent, { type: "citation" }>,
): ChatSessionState {
  const { messageId, ...citation } = event.payload;
  return {
    ...state,
    messages: state.messages.map((message) =>
      message.id === messageId && message.role === "assistant"
        ? { ...message, citations: [...(message.citations ?? []), citation] }
        : message,
    ),
  };
}

function applyDoneEvent(
  state: ChatSessionState,
  event: Extract<ChatStreamEvent, { type: "done" }>,
): ChatSessionState {
  return {
    ...state,
    activeMessageId: null,
    messages: state.messages.map((message) =>
      message.id === event.payload.messageId
        ? { ...message, status: event.payload.status === "stopped" ? "stopped" : "complete" }
        : message,
    ),
  };
}

function applyErrorEvent(
  state: ChatSessionState,
  event: Extract<ChatStreamEvent, { type: "error" }>,
): ChatSessionState {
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

function applyWarningEvent(
  state: ChatSessionState,
  event: Extract<ChatStreamEvent, { type: "warning" }>,
): ChatSessionState {
  if (event.payload.code !== "saving_unavailable") return state;
  return { ...state, savingUnavailable: true };
}

function applyFinalStreamEvent(state: ChatSessionState, event: ChatStreamEvent): ChatSessionState {
  if (event.type === "done") return applyDoneEvent(state, event);
  if (event.type === "error") return applyErrorEvent(state, event);
  if (event.type === "warning") return applyWarningEvent(state, event);
  return state;
}

function applyStreamEvent(state: ChatSessionState, event: ChatStreamEvent): ChatSessionState {
  if (event.type === "token") return applyTokenEvent(state, event);
  if (event.type === "citation") return applyCitationEvent(state, event);
  return applyFinalStreamEvent(state, event);
}

function reduceSecondaryAction(state: ChatSessionState, action: StreamAction): ChatSessionState {
  if (action.type === "start-new-chat") return startNewChatState(state);
  if (action.type === "request-failed") return failRequest(state, action);
  if (action.type === "stream-event") return applyStreamEvent(state, action.event);
  return state;
}

export function chatSessionReducer(
  state: ChatSessionState,
  action: StreamAction,
): ChatSessionState {
  if (action.type === "submit") return submitMessage(state, action);
  if (action.type === "load-conversation") return loadConversationState(state, action);
  return reduceSecondaryAction(state, action);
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

function notifyOllamaUnreachable(
  event: ChatStreamEvent,
  onOllamaUnreachable?: (hint: string) => void,
) {
  if (event.type !== "error") return;
  if (event.payload.code !== "ollama_unreachable") return;
  onOllamaUnreachable?.(event.payload.hint ?? "ollama serve");
}

function applyStreamEventToState(
  event: ChatStreamEvent,
  setState: Dispatch<SetStateAction<ChatSessionState>>,
) {
  setState((current) => {
    const next = chatSessionReducer(current, { type: "stream-event", event });
    return event.type === "token" ? { ...next, activeMessageId: event.payload.messageId } : next;
  });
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
          { question: trimmed, history, conversationId: state.conversationId },
          {
            onEvent: (event) => {
              notifyOllamaUnreachable(event, onOllamaUnreachable);
              applyStreamEventToState(event, setState);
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
