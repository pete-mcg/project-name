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
  onDeleteConversation?: (id: string) => void | Promise<void>;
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
      {loading ? <p className="text-sm text-muted-foreground">Loading conversations...</p> : null}
      {!loading && conversations.length === 0 ? (
        <Empty className="min-h-48 border">
          <EmptyHeader>
            <EmptyTitle>No saved conversations - start a new chat</EmptyTitle>
            <EmptyDescription>Ask a question to save your first conversation.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : null}
      {conversations.length > 0 ? (
        <ul className="flex min-h-0 flex-col gap-2 overflow-auto">
          {conversations.map((conversation) => {
            const selected = selectedConversationId === conversation.id;
            const rowError = rowErrors[conversation.id];
            const deleting = deletingConversationId === conversation.id;
            return (
              <li
                key={conversation.id}
                aria-label={conversation.title}
                className="flex flex-col gap-1"
              >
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
                        {formatLatestTimestamp(conversation.last_message_at)}
                      </span>
                    </span>
                  </Button>
                  {onDeleteConversation ? (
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
                  ) : null}
                </div>
                {rowError ? (
                  <p className="px-3 text-xs text-destructive">Conversation cannot be loaded.</p>
                ) : null}
              </li>
            );
          })}
        </ul>
      ) : null}
    </aside>
  );
}
