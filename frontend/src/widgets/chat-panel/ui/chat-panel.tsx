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
              key={`${citation.chunkId}-${index}`}
              type="button"
              variant="outline"
              size="sm"
              aria-expanded={isOpen}
              aria-label={`Citation ${index + 1}: ${citation.sourceFilename}`}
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
            key={`panel-${citation.chunkId}-${index}`}
            className="rounded-md border bg-background p-2 text-xs"
          >
            <p className="font-semibold">{citation.sourceFilename}</p>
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

function messageBubbleClass(message: ChatMessage) {
  if (message.role === "user") {
    return "ml-auto max-w-[80%] rounded-md bg-primary px-3 py-2 text-primary-foreground";
  }
  return "mr-auto max-w-[80%] rounded-md bg-muted px-3 py-2 text-foreground";
}

function MessageText({ message }: { message: ChatMessage }) {
  const fallback = message.status === "streaming" ? " " : "";
  return (
    <p className="whitespace-pre-wrap break-words text-sm leading-6">
      {message.content || fallback}
    </p>
  );
}

function getMessageCitations(message: ChatMessage): Citation[] {
  if (message.role !== "assistant") return [];
  return message.citations ?? [];
}

function MessageCitations({ message }: { message: ChatMessage }) {
  const citations = getMessageCitations(message);
  if (citations.length === 0) return null;
  return <CitationsRegion citations={citations} />;
}

function MessageError({ message }: { message: ChatMessage }) {
  if (message.status !== "error" || !message.error) return null;
  return (
    <Alert variant="destructive" className="mt-2">
      <AlertDescription>{message.error}</AlertDescription>
    </Alert>
  );
}

function ModelFailureAction({ message }: { message: ChatMessage }) {
  if (message.status !== "error" || message.errorCode !== "model_failed") return null;
  return (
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
  );
}

function StoppedStatus({ message }: { message: ChatMessage }) {
  if (message.status !== "stopped") return null;
  return <p className="mt-2 text-xs text-muted-foreground">Stopped</p>;
}

function shouldShowEmptyPrompt(input: string, blockedEmptySubmit: boolean) {
  const isEmpty = input.trim().length === 0;
  return blockedEmptySubmit || (input.length > 0 && isEmpty);
}

function getEmptyPromptId(showEmptyPrompt: boolean) {
  return showEmptyPrompt ? "chat-question-error" : undefined;
}

function ChatQuestionError({ showEmptyPrompt }: { showEmptyPrompt: boolean }) {
  if (!showEmptyPrompt) return null;
  return (
    <p id="chat-question-error" className="text-sm text-destructive">
      Enter a question first.
    </p>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  return (
    <article className={messageBubbleClass(message)}>
      <MessageText message={message} />
      <MessageCitations message={message} />
      <MessageError message={message} />
      <ModelFailureAction message={message} />
      <StoppedStatus message={message} />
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
  const showEmptyPrompt = shouldShowEmptyPrompt(input, blockedEmptySubmit);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isEmpty) {
      setBlockedEmptySubmit(true);
      return;
    }
    setBlockedEmptySubmit(false);
    onSubmit(input);
  }

  function handleInputChange(value: string) {
    setInput(value);
    if (value.trim().length > 0) setBlockedEmptySubmit(false);
  }

  return (
    <form className="flex flex-col gap-2" onSubmit={handleSubmit}>
      <Label htmlFor="chat-question">Question</Label>
      <Textarea
        id="chat-question"
        value={input}
        onChange={(event) => handleInputChange(event.target.value)}
        placeholder="Ask about your documents"
        disabled={isStreaming}
        aria-invalid={showEmptyPrompt}
        aria-describedby={getEmptyPromptId(showEmptyPrompt)}
        className="min-h-24 resize-y"
      />
      <ChatQuestionError showEmptyPrompt={showEmptyPrompt} />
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
