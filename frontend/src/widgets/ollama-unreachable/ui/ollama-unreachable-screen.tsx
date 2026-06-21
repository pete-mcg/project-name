import { Alert, AlertDescription, AlertTitle } from "@shared/ui/alert";
import { Button } from "@shared/ui/button";

export interface OllamaUnreachableScreenProps {
  startCommand: string;
  errorDetail?: string | null;
  onRetry: () => void | Promise<void>;
  isRetrying: boolean;
}

export function OllamaUnreachableScreen({
  startCommand,
  errorDetail,
  onRetry,
  isRetrying,
}: OllamaUnreachableScreenProps) {
  return (
    <Alert variant="destructive" aria-live="assertive">
      <AlertTitle>Ollama is not reachable</AlertTitle>
      <AlertDescription>
        <p>Start your local model service, then retry. Run this command in a terminal:</p>
        <pre className="rounded bg-muted px-2 py-1 text-xs">
          <code>{startCommand}</code>
        </pre>
        {errorDetail ? <p className="text-xs text-muted-foreground">{errorDetail}</p> : null}
        <Button
          type="button"
          onClick={() => void onRetry()}
          disabled={isRetrying}
          aria-label="Retry connection"
        >
          {isRetrying ? "Retrying…" : "Retry"}
        </Button>
      </AlertDescription>
    </Alert>
  );
}
