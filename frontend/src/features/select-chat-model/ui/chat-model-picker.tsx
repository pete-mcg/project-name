import { Alert, AlertDescription, AlertTitle, Button, Label } from "@shared/ui";
import type { ChatModelState } from "../model/use-chat-model";

export type { ChatModelState };

type Props = {
  state: ChatModelState;
  onSelect: (name: string) => void;
  onRefresh: () => void;
  selectError?: string | null;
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

export function ChatModelPicker({ state, onSelect, onRefresh, selectError }: Props) {
  return (
    <div className="flex flex-col gap-3">
      <h2 className="text-lg font-semibold">Chat model</h2>
      {state.status === "loading" ? (
        <p className="text-sm text-muted-foreground">Loading...</p>
      ) : null}
      {state.status === "ready" ? (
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
      ) : null}
      {state.status === "no-models" || state.status === "unreachable" ? (
        <Instructions startCommand={state.startCommand} onRefresh={onRefresh} />
      ) : null}
      {state.status === "error" ? (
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
      ) : null}
    </div>
  );
}
