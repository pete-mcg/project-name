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

export function ChatPage() {
  const [ollamaUnreachable, setOllamaUnreachable] = useState<OllamaUnreachableState | null>(null);
  const [retryingOllama, setRetryingOllama] = useState(false);
  const chatSession = useChatSession({
    onOllamaUnreachable: (hint) => setOllamaUnreachable({ startCommand: hint, error: null }),
  });
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deletingConversationId, setDeletingConversationId] = useState<string | null>(null);
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(null);
  const [rowErrors, setRowErrors] = useState<Record<string, string>>({});
  const [folders, setFolders] = useState<Folder[] | null>(null);
  const [recoveryFailed, setRecoveryFailed] = useState(false);
  const [addFolderDialogOpen, setAddFolderDialogOpen] = useState(false);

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

  useEffect(() => {
    let cancelled = false;
    async function checkOllama() {
      try {
        const status = await fetchLlmStatus();
        if (cancelled) return;
        if (!status.reachable) {
          setOllamaUnreachable({
            startCommand: status.start_command,
            error: status.error ?? null,
          });
        }
      } catch {
        // Backend itself is down — out of scope for this AC.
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
      if (status.reachable) {
        setOllamaUnreachable(null);
      } else {
        setOllamaUnreachable({
          startCommand: status.start_command,
          error: status.error ?? null,
        });
      }
    } catch {
      // keep surface visible
    } finally {
      setRetryingOllama(false);
    }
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
        setRowErrors((current) => {
          const next = { ...current };
          delete next[id];
          return next;
        });
      } catch (error) {
        const message =
          error instanceof ConversationApiError &&
          error.detail.includes("Conversation cannot be loaded")
            ? error.detail
            : "Conversation cannot be loaded.";
        setRowErrors((current) => ({ ...current, [id]: message }));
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
        setRowErrors((current) => {
          const next = { ...current };
          delete next[id];
          return next;
        });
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

  return (
    <main className="flex min-h-0 flex-1 flex-col bg-background">
      {ollamaUnreachable ? (
        <div className="m-4 mb-0">
          <OllamaUnreachableScreen
            startCommand={ollamaUnreachable.startCommand}
            errorDetail={ollamaUnreachable.error}
            onRetry={handleRetryOllama}
            isRetrying={retryingOllama}
          />
        </div>
      ) : null}
      {chatSession.savingUnavailable ? (
        <Alert variant="destructive" className="m-4 mb-0">
          <AlertDescription>
            Saving is unavailable. Current session will not persist.
          </AlertDescription>
        </Alert>
      ) : null}
      {folders === null ? null : folders.length === 0 ? (
        <NoFoldersEmptyState
          recoveryFailed={recoveryFailed}
          onAddFolder={() => setAddFolderDialogOpen(true)}
        />
      ) : (
        <div className="grid min-h-0 flex-1 grid-cols-1 md:grid-cols-[18rem_1fr]">
          <div className="flex min-h-0 flex-col">
            {historyError ? (
              <Alert variant="destructive" className="m-4 mb-0">
                <AlertDescription>{historyError}</AlertDescription>
              </Alert>
            ) : null}
            {deleteError ? (
              <Alert variant="destructive" className="m-4 mb-0">
                <AlertDescription>{deleteError}</AlertDescription>
              </Alert>
            ) : null}
            <HistorySidebar
              conversations={conversations}
              loading={historyLoading}
              selectedConversationId={selectedConversationId}
              rowErrors={rowErrors}
              deletingConversationId={deletingConversationId}
              onOpenConversation={(id) => void openConversation(id)}
              onDeleteConversation={(id) => void handleDeleteConversation(id)}
            />
          </div>
          <ChatPanel session={chatSession} />
        </div>
      )}
      <AddFolderDialog
        open={addFolderDialogOpen}
        onOpenChange={setAddFolderDialogOpen}
        onAdded={(folder) => setFolders((current) => [...(current ?? []), folder])}
      />
    </main>
  );
}
