import type { ConversationSummary } from "@shared/api";
import { Button, Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@shared/ui";
import { cn } from "@shared/lib/utils";

type HistorySidebarProps = {
  conversations: ConversationSummary[];
  loading?: boolean;
  selectedConversationId: string | null;
  rowErrors: Record<string, string>;
  onOpenConversation: (id: string) => void;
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
  onOpenConversation,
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
            return (
              <li
                key={conversation.id}
                aria-label={conversation.title}
                className="flex flex-col gap-1"
              >
                <Button
                  type="button"
                  variant={selected ? "secondary" : "ghost"}
                  className={cn("h-auto w-full justify-start px-3 py-2 text-left")}
                  aria-label={`Open conversation: ${conversation.title}`}
                  onClick={() => onOpenConversation(conversation.id)}
                >
                  <span className="flex min-w-0 flex-col gap-1">
                    <span className="truncate text-sm font-medium">{conversation.title}</span>
                    <span className="text-xs text-muted-foreground">
                      {formatLatestTimestamp(conversation.last_message_at)}
                    </span>
                  </span>
                </Button>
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
