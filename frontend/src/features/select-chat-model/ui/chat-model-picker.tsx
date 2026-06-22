import { Alert, AlertDescription, AlertTitle, Button, Label } from "@shared/ui";
import type { ChatModelState } from "../model/use-chat-model";

export type { ChatModelState };

type Props = {
  state: ChatModelState;
  onSelect: (name: string) => void;
  onRefresh: () => void;
  selectError?: string | null | undefined;
};

function Instructions({
  startCommand,
  onRefresh,
}: {
  startCommand: string;
  onRefresh: () => void;
}) {
  return (
    <div className="flex flex-col gap-3">
      <Alert>
        <AlertTitle>No local models detected.</AlertTitle>
        <AlertDescription className="flex flex-col gap-2">
          <span>Start your local model service and pull a model. Run:</span>
          <pre className="overflow-x-auto rounded-md bg-muted p-2">
            <code>{startCommand}</code>
          </pre>
          <span>Then install a model, e.g. `ollama pull phi3:mini`, and refresh this page.</span>
        </AlertDescription>
      </Alert>
      <div>
        <Button type="button" variant="outline" onClick={onRefresh}>
          Refresh
        </Button>
      </div>
    </div>
  );
}

function ReadyModelPicker({
  state,
  onSelect,
  selectError,
}: {
  state: Extract<ChatModelState, { status: "ready" }>;
  onSelect: (name: string) => void;
  selectError?: string | null | undefined;
}) {
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor="chat-model-select">Chat model</Label>
      <select
        id="chat-model-select"
        aria-label="Chat model"
        value={state.selected}
        onChange={(event) => onSelect(event.target.value)}
        className="h-9 w-full max-w-sm rounded-md border border-input bg-background px-3 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50"
      >
        {state.available.map((model) => (
          <option key={model} value={model}>
            {model}
          </option>
        ))}
      </select>
      {selectError ? (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{selectError}</AlertDescription>
        </Alert>
      ) : null}
    </div>
  );
}

function ErrorModelPicker({
  state,
  onRefresh,
}: {
  state: Extract<ChatModelState, { status: "error" }>;
  onRefresh: () => void;
}) {
  return (
    <Alert variant="destructive" role="alert">
      <AlertTitle>Could not load chat models</AlertTitle>
      <AlertDescription className="flex flex-col gap-3">
        <span>{state.message}</span>
        <span>
          <Button type="button" variant="outline" onClick={onRefresh}>
            Retry
          </Button>
        </span>
      </AlertDescription>
    </Alert>
  );
}

function RemainingModelPickerStatus({
  state,
  onRefresh,
}: {
  state: Exclude<ChatModelState, { status: "loading" } | { status: "ready" }>;
  onRefresh: () => void;
}) {
  if (state.status === "error") return <ErrorModelPicker state={state} onRefresh={onRefresh} />;
  return <Instructions startCommand={state.startCommand} onRefresh={onRefresh} />;
}

function ModelPickerStatus({ state, onSelect, onRefresh, selectError }: Props) {
  if (state.status === "loading")
    return <p className="text-sm text-muted-foreground">Loading...</p>;
  if (state.status === "ready") {
    return <ReadyModelPicker state={state} onSelect={onSelect} selectError={selectError} />;
  }
  return <RemainingModelPickerStatus state={state} onRefresh={onRefresh} />;
}

export function ChatModelPicker({ state, onSelect, onRefresh, selectError }: Props) {
  return (
    <div className="flex flex-col gap-3">
      <h2 className="text-lg font-semibold">Chat model</h2>
      <ModelPickerStatus
        state={state}
        onSelect={onSelect}
        onRefresh={onRefresh}
        selectError={selectError}
      />
    </div>
  );
}
