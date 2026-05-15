import { useState, type FormEvent } from "react";
import type { ChatMessage } from "@entities/message";
import { useChatSession } from "@features/send-message";
import { StopGenerationButton } from "@features/stop-generation";
import { Alert, AlertDescription, Button, Label, Textarea } from "@shared/ui";

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";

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
      {message.status === "error" && message.error ? (
        <Alert variant="destructive" className="mt-2">
          <AlertDescription>{message.error}</AlertDescription>
        </Alert>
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

export function ChatPanel() {
  const { messages, input, setInput, isStreaming, submit, stop } = useChatSession();

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-4 p-4">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Chat</h1>
          <p className="text-sm text-muted-foreground">Local answers from indexed documents.</p>
        </div>
        <StopGenerationButton visible={isStreaming} onStop={() => void stop()} />
      </header>
      <MessageList messages={messages} />
      <ChatInputBar input={input} setInput={setInput} isStreaming={isStreaming} onSubmit={submit} />
    </main>
  );
}
