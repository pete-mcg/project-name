import type { ConversationSummary } from "@shared/api";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
  Button,
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@shared/ui";
import { cn } from "@shared/lib/utils";
import { Trash2Icon } from "lucide-react";

type HistorySidebarProps = {
  conversations: ConversationSummary[];
  loading?: boolean;
  selectedConversationId: string | null;
  rowErrors: Record<string, string>;
  deletingConversationId?: string | null;
  onOpenConversation: (id: string) => void;
  onDeleteConversation?: ((id: string) => void | Promise<void>) | undefined;
};

const timestampFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

function formatLatestTimestamp(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return timestampFormatter.format(date);
}

function DeleteConversationButton({
  conversation,
  deleting,
  onDeleteConversation,
}: {
  conversation: ConversationSummary;
  deleting: boolean;
  onDeleteConversation?: ((id: string) => void | Promise<void>) | undefined;
}) {
  if (!onDeleteConversation) return null;
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          aria-label={`Delete conversation: ${conversation.title}`}
          disabled={deleting}
        >
          <Trash2Icon data-icon="inline-start" />
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete conversation?</AlertDialogTitle>
          <AlertDialogDescription>
            This conversation will be removed from local history.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            onClick={() => void onDeleteConversation(conversation.id)}
          >
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

function HistoryRow({
  conversation,
  selected,
  rowError,
  deleting,
  onOpenConversation,
  onDeleteConversation,
}: {
  conversation: ConversationSummary;
  selected: boolean;
  rowError?: string | undefined;
  deleting: boolean;
  onOpenConversation: (id: string) => void;
  onDeleteConversation?: ((id: string) => void | Promise<void>) | undefined;
}) {
  return (
    <li key={conversation.id} aria-label={conversation.title} className="flex flex-col gap-1">
      <div className="flex items-start gap-1">
        <Button
          type="button"
          variant={selected ? "secondary" : "ghost"}
          className={cn("h-auto min-w-0 flex-1 justify-start px-3 py-2 text-left")}
          aria-label={`Open conversation: ${conversation.title}`}
          disabled={deleting}
          onClick={() => onOpenConversation(conversation.id)}
        >
          <span className="flex min-w-0 flex-col gap-1">
            <span className="truncate text-sm font-medium">{conversation.title}</span>
            <span className="text-xs text-muted-foreground">
              {formatLatestTimestamp(conversation.lastMessageAt)}
            </span>
          </span>
        </Button>
        <DeleteConversationButton
          conversation={conversation}
          deleting={deleting}
          onDeleteConversation={onDeleteConversation}
        />
      </div>
      {rowError ? (
        <p className="px-3 text-xs text-destructive">Conversation cannot be loaded.</p>
      ) : null}
    </li>
  );
}

function HistoryList({
  conversations,
  selectedConversationId,
  rowErrors,
  deletingConversationId,
  onOpenConversation,
  onDeleteConversation,
}: Omit<HistorySidebarProps, "loading">) {
  if (conversations.length === 0) return null;
  return (
    <ul className="flex min-h-0 flex-col gap-2 overflow-auto">
      {conversations.map((conversation) => (
        <HistoryRow
          key={conversation.id}
          conversation={conversation}
          selected={selectedConversationId === conversation.id}
          rowError={rowErrors[conversation.id]}
          deleting={deletingConversationId === conversation.id}
          onOpenConversation={onOpenConversation}
          onDeleteConversation={onDeleteConversation}
        />
      ))}
    </ul>
  );
}

function LoadingHistory({ loading }: { loading: boolean }) {
  if (!loading) return null;
  return <p className="text-sm text-muted-foreground">Loading conversations...</p>;
}

function EmptyHistory({
  loading,
  conversations,
}: {
  loading: boolean;
  conversations: ConversationSummary[];
}) {
  if (loading || conversations.length > 0) return null;
  return (
    <Empty className="min-h-48 border">
      <EmptyHeader>
        <EmptyTitle>No saved conversations - start a new chat</EmptyTitle>
        <EmptyDescription>Ask a question to save your first conversation.</EmptyDescription>
      </EmptyHeader>
    </Empty>
  );
}

export function HistorySidebar({
  conversations,
  loading = false,
  selectedConversationId,
  rowErrors,
  deletingConversationId = null,
  onOpenConversation,
  onDeleteConversation,
}: HistorySidebarProps) {
  return (
    <aside
      aria-label="Conversation history"
      className="flex min-h-0 flex-col gap-3 border-b bg-background p-4 md:border-r md:border-b-0"
    >
      <div>
        <h2 className="text-base font-semibold">History</h2>
        <p className="text-sm text-muted-foreground">Saved conversations</p>
      </div>
      <LoadingHistory loading={loading} />
      <EmptyHistory loading={loading} conversations={conversations} />
      <HistoryList
        conversations={conversations}
        selectedConversationId={selectedConversationId}
        rowErrors={rowErrors}
        deletingConversationId={deletingConversationId}
        onOpenConversation={onOpenConversation}
        onDeleteConversation={onDeleteConversation}
      />
    </aside>
  );
}
