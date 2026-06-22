import { useCallback, useEffect, useState } from "react";
import { AddFolderDialog } from "@features/add-folder";
import { useChatSession } from "@features/send-message";
import {
  ConversationApiError,
  deleteConversation,
  fetchLlmStatus,
  getConversation,
  listFolders,
  listConversations,
  type ConversationSummary,
} from "@shared/api";
import type { Folder } from "@entities/folder";
import { Alert, AlertDescription } from "@shared/ui";
import { ChatPanel } from "@widgets/chat-panel";
import { HistorySidebar } from "@widgets/history-sidebar";
import { NoFoldersEmptyState } from "@widgets/no-folders-empty-state";
import { OllamaUnreachableScreen } from "@widgets/ollama-unreachable";

type OllamaUnreachableState = {
  startCommand: string;
  error: string | null;
};

type ChatSession = ReturnType<typeof useChatSession>;

function useOllamaStatus() {
  const [ollamaUnreachable, setOllamaUnreachable] = useState<OllamaUnreachableState | null>(null);
  const [retryingOllama, setRetryingOllama] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function checkOllama() {
      try {
        const status = await fetchLlmStatus();
        if (cancelled) return;
        if (!status.reachable) {
          setOllamaUnreachable({
            startCommand: status.startCommand,
            error: status.error ?? null,
          });
        }
      } catch {
        // Backend itself is down - out of scope for this AC.
      }
    }
    void checkOllama();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleRetryOllama = useCallback(async () => {
    setRetryingOllama(true);
    try {
      const status = await fetchLlmStatus();
      setOllamaUnreachable(
        status.reachable
          ? null
          : {
              startCommand: status.startCommand,
              error: status.error ?? null,
            },
      );
    } catch {
      // keep surface visible
    } finally {
      setRetryingOllama(false);
    }
  }, []);

  return {
    ollamaUnreachable,
    retryingOllama,
    handleRetryOllama,
    setOllamaUnreachable,
  };
}

function useFolders() {
  const [folders, setFolders] = useState<Folder[] | null>(null);
  const [recoveryFailed, setRecoveryFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function loadFolders() {
      try {
        const result = await listFolders();
        if (cancelled) return;
        setFolders(result.folders);
        setRecoveryFailed(result.recoveryFailed);
      } catch {
        if (!cancelled) {
          setFolders([]);
          setRecoveryFailed(true);
        }
      }
    }
    void loadFolders();
    return () => {
      cancelled = true;
    };
  }, []);

  return { folders, setFolders, recoveryFailed };
}

function getOpenConversationError(error: unknown) {
  if (
    error instanceof ConversationApiError &&
    error.detail.includes("Conversation cannot be loaded")
  ) {
    return error.detail;
  }
  return "Conversation cannot be loaded.";
}

function removeRowError(current: Record<string, string>, id: string) {
  const next = { ...current };
  delete next[id];
  return next;
}

function useConversationHistory(chatSession: ChatSession) {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deletingConversationId, setDeletingConversationId] = useState<string | null>(null);
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
  const [rowErrors, setRowErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    let cancelled = false;
    async function loadHistory() {
      try {
        const summaries = await listConversations();
        if (!cancelled) setConversations(summaries);
      } catch {
        if (!cancelled) setHistoryError("Conversation history cannot be loaded.");
      } finally {
        if (!cancelled) setHistoryLoading(false);
      }
    }
    void loadHistory();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!chatSession.conversationId || chatSession.isStreaming) return;
    let cancelled = false;
    async function refreshHistory() {
      try {
        const summaries = await listConversations();
        if (!cancelled) setConversations(summaries);
      } catch {
        if (!cancelled) setHistoryError("Conversation history cannot be loaded.");
      }
    }
    void refreshHistory();
    return () => {
      cancelled = true;
    };
  }, [chatSession.conversationId, chatSession.isStreaming]);

  const openConversation = useCallback(
    async (id: string) => {
      try {
        const detail = await getConversation(id);
        chatSession.loadConversation(detail);
        setSelectedConversationId(id);
        setRowErrors((current) => removeRowError(current, id));
      } catch (error) {
        setRowErrors((current) => ({ ...current, [id]: getOpenConversationError(error) }));
      }
    },
    [chatSession],
  );

  const handleDeleteConversation = useCallback(
    async (id: string) => {
      setDeleteError(null);
      setDeletingConversationId(id);
      try {
        await deleteConversation(id);
        setConversations((current) => current.filter((conversation) => conversation.id !== id));
        setRowErrors((current) => removeRowError(current, id));
        if (selectedConversationId === id) {
          setSelectedConversationId(null);
          void chatSession.startNewChat();
        }
      } catch (error) {
        const reason = error instanceof ConversationApiError ? error.detail : "Deletion failed.";
        setDeleteError(`Conversation could not be deleted. ${reason}`);
      } finally {
        setDeletingConversationId(null);
      }
    },
    [chatSession, selectedConversationId],
  );

  return {
    conversations,
    historyLoading,
    historyError,
    deleteError,
    deletingConversationId,
    selectedConversationId,
    rowErrors,
    openConversation,
    handleDeleteConversation,
  };
}

function StatusAlerts({
  ollamaUnreachable,
  retryingOllama,
  savingUnavailable,
  onRetryOllama,
}: {
  ollamaUnreachable: OllamaUnreachableState | null;
  retryingOllama: boolean;
  savingUnavailable: boolean;
  onRetryOllama: () => void;
}) {
  return (
    <>
      {ollamaUnreachable ? (
        <div className="m-4 mb-0">
          <OllamaUnreachableScreen
            startCommand={ollamaUnreachable.startCommand}
            errorDetail={ollamaUnreachable.error}
            onRetry={onRetryOllama}
            isRetrying={retryingOllama}
          />
        </div>
      ) : null}
      {savingUnavailable ? (
        <Alert variant="destructive" className="m-4 mb-0">
          <AlertDescription>
            Saving is unavailable. Current session will not persist.
          </AlertDescription>
        </Alert>
      ) : null}
    </>
  );
}

function ChatWorkspace({
  chatSession,
  history,
}: {
  chatSession: ChatSession;
  history: ReturnType<typeof useConversationHistory>;
}) {
  return (
    <div className="grid min-h-0 flex-1 grid-cols-1 md:grid-cols-[18rem_1fr]">
      <div className="flex min-h-0 flex-col">
        {history.historyError ? (
          <Alert variant="destructive" className="m-4 mb-0">
            <AlertDescription>{history.historyError}</AlertDescription>
          </Alert>
        ) : null}
        {history.deleteError ? (
          <Alert variant="destructive" className="m-4 mb-0">
            <AlertDescription>{history.deleteError}</AlertDescription>
          </Alert>
        ) : null}
        <HistorySidebar
          conversations={history.conversations}
          loading={history.historyLoading}
          selectedConversationId={history.selectedConversationId}
          rowErrors={history.rowErrors}
          deletingConversationId={history.deletingConversationId}
          onOpenConversation={(id) => void history.openConversation(id)}
          onDeleteConversation={(id) => void history.handleDeleteConversation(id)}
        />
      </div>
      <ChatPanel session={chatSession} />
    </div>
  );
}

function ChatPageBody({
  folders,
  recoveryFailed,
  onAddFolder,
  chatSession,
  history,
}: {
  folders: Folder[] | null;
  recoveryFailed: boolean;
  onAddFolder: () => void;
  chatSession: ChatSession;
  history: ReturnType<typeof useConversationHistory>;
}) {
  if (folders === null) return null;
  if (folders.length === 0) {
    return <NoFoldersEmptyState recoveryFailed={recoveryFailed} onAddFolder={onAddFolder} />;
  }
  return <ChatWorkspace chatSession={chatSession} history={history} />;
}

export function ChatPage() {
  const { ollamaUnreachable, retryingOllama, handleRetryOllama, setOllamaUnreachable } =
    useOllamaStatus();
  const chatSession = useChatSession({
    onOllamaUnreachable: (hint) => setOllamaUnreachable({ startCommand: hint, error: null }),
  });
  const history = useConversationHistory(chatSession);
  const { folders, setFolders, recoveryFailed } = useFolders();
  const [addFolderDialogOpen, setAddFolderDialogOpen] = useState(false);

  return (
    <main className="flex min-h-0 flex-1 flex-col bg-background">
      <StatusAlerts
        ollamaUnreachable={ollamaUnreachable}
        retryingOllama={retryingOllama}
        savingUnavailable={chatSession.savingUnavailable}
        onRetryOllama={handleRetryOllama}
      />
      <ChatPageBody
        folders={folders}
        recoveryFailed={recoveryFailed}
        onAddFolder={() => setAddFolderDialogOpen(true)}
        chatSession={chatSession}
        history={history}
      />
      <AddFolderDialog
        open={addFolderDialogOpen}
        onOpenChange={setAddFolderDialogOpen}
        onAdded={(folder) => setFolders((current) => [...(current ?? []), folder])}
      />
    </main>
  );
}
