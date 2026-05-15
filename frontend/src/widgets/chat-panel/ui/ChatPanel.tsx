import { useState, type FormEvent } from "react";
import type { Citation } from "@entities/citation";
import type { ChatMessage } from "@entities/message";
import { useChatSession } from "@features/send-message";
import { StopGenerationButton } from "@features/stop-generation";
import { Alert, AlertDescription, Button, Label, Textarea } from "@shared/ui";

type ChatPanelSession = ReturnType<typeof useChatSession>;

function CitationsRegion({ citations }: { citations: Citation[] }) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  function toggle(index: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  }

  return (
    <section aria-label="Citations" className="mt-2 flex flex-col gap-2">
      <div className="flex flex-wrap gap-1">
        {citations.map((citation, index) => {
          const isOpen = expanded.has(index);
          return (
            <Button
              key={`${citation.chunk_id}-${index}`}
              type="button"
              variant="outline"
              size="sm"
              aria-expanded={isOpen}
              aria-label={`Citation ${index + 1}: ${citation.source_filename}`}
              onClick={() => toggle(index)}
              className="h-6 px-2 py-0 text-xs"
            >
              [{index + 1}]
            </Button>
          );
        })}
      </div>
      {citations.map((citation, index) =>
        expanded.has(index) ? (
          <div
            key={`panel-${citation.chunk_id}-${index}`}
            className="rounded-md border bg-background p-2 text-xs"
          >
            <p className="font-semibold">{citation.source_filename}</p>
            <pre className="mt-1 whitespace-pre-wrap break-words font-sans text-xs text-muted-foreground">
              {citation.snippet}
            </pre>
          </div>
        ) : null,
      )}
    </section>
  );
}

function navigateToPicker() {
  window.history.pushState(null, "", "/settings#chat-model-picker");
  window.dispatchEvent(new PopStateEvent("popstate"));
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const hasCitations = message.role === "assistant" && (message.citations?.length ?? 0) > 0;

  return (
    <article
      className={
        isUser
          ? "ml-auto max-w-[80%] rounded-md bg-primary px-3 py-2 text-primary-foreground"
          : "mr-auto max-w-[80%] rounded-md bg-muted px-3 py-2 text-foreground"
      }
    >
      <p className="whitespace-pre-wrap break-words text-sm leading-6">
        {message.content || (message.status === "streaming" ? " " : "")}
      </p>
      {hasCitations ? <CitationsRegion citations={message.citations ?? []} /> : null}
      {message.status === "error" && message.error ? (
        <Alert variant="destructive" className="mt-2">
          <AlertDescription>{message.error}</AlertDescription>
        </Alert>
      ) : null}
      {message.status === "error" && message.errorCode === "model_failed" ? (
        <Button
          type="button"
          variant="outline"
          size="sm"
          aria-label="Choose a different model"
          className="mt-2"
          onClick={navigateToPicker}
        >
          Choose a different model
        </Button>
      ) : null}
      {message.status === "stopped" ? (
        <p className="mt-2 text-xs text-muted-foreground">Stopped</p>
      ) : null}
    </article>
  );
}

function MessageList({ messages }: { messages: ChatMessage[] }) {
  return (
    <section aria-label="Messages" className="flex min-h-[24rem] flex-col gap-3">
      {messages.length === 0 ? (
        <p className="py-12 text-center text-sm text-muted-foreground">
          Ask a question about your indexed documents.
        </p>
      ) : (
        messages.map((message) => <MessageBubble key={message.id} message={message} />)
      )}
    </section>
  );
}

function ChatInputBar({
  input,
  setInput,
  isStreaming,
  onSubmit,
}: {
  input: string;
  setInput: (value: string) => void;
  isStreaming: boolean;
  onSubmit: (question: string) => void;
}) {
  const [blockedEmptySubmit, setBlockedEmptySubmit] = useState(false);
  const isEmpty = input.trim().length === 0;
  const showEmptyPrompt = blockedEmptySubmit || (input.length > 0 && isEmpty);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isEmpty) {
      setBlockedEmptySubmit(true);
      return;
    }
    setBlockedEmptySubmit(false);
    onSubmit(input);
  }

  return (
    <form className="flex flex-col gap-2" onSubmit={handleSubmit}>
      <Label htmlFor="chat-question">Question</Label>
      <Textarea
        id="chat-question"
        value={input}
        onChange={(event) => {
          setInput(event.target.value);
          if (event.target.value.trim().length > 0) setBlockedEmptySubmit(false);
        }}
        placeholder="Ask about your documents"
        disabled={isStreaming}
        aria-invalid={showEmptyPrompt}
        aria-describedby={showEmptyPrompt ? "chat-question-error" : undefined}
        className="min-h-24 resize-y"
      />
      {showEmptyPrompt ? (
        <p id="chat-question-error" className="text-sm text-destructive">
          Enter a question first.
        </p>
      ) : null}
      <div className="flex justify-end">
        <Button type="submit" disabled={isEmpty || isStreaming}>
          Send
        </Button>
      </div>
    </form>
  );
}

function ChatPanelContent({ session }: { session: ChatPanelSession }) {
  const { messages, input, setInput, isStreaming, submit, stop, startNewChat } = session;

  return (
    <main className="flex min-h-0 w-full flex-1 flex-col gap-4 p-4">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Chat</h1>
          <p className="text-sm text-muted-foreground">Local answers from indexed documents.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" onClick={() => void startNewChat()}>
            New chat
          </Button>
          <StopGenerationButton visible={isStreaming} onStop={() => void stop()} />
        </div>
      </header>
      <MessageList messages={messages} />
      <ChatInputBar input={input} setInput={setInput} isStreaming={isStreaming} onSubmit={submit} />
    </main>
  );
}

function UncontrolledChatPanel() {
  const session = useChatSession();
  return <ChatPanelContent session={session} />;
}

export function ChatPanel({ session }: { session?: ChatPanelSession }) {
  if (session) return <ChatPanelContent session={session} />;
  return <UncontrolledChatPanel />;
}
