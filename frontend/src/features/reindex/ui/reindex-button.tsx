import { useState } from "react";
import { RefreshCwIcon } from "lucide-react";
import { Alert, AlertDescription, AlertTitle, Button } from "@shared/ui";
import { IndexingAlreadyRunningError, startIndexingRun } from "@shared/api";

export type ReindexButtonProps = {
  onRunStarted?: (runId: string) => void;
  onRunAlreadyRunning?: (runId: string) => void;
};

export function ReindexButton({ onRunStarted, onRunAlreadyRunning }: ReindexButtonProps) {
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function handleIndexingError(err: unknown) {
    if (err instanceof IndexingAlreadyRunningError) {
      setNotice("indexing is already underway");
      onRunAlreadyRunning?.(err.runId);
      return;
    }
    setError(err instanceof Error ? err.message : "Failed to start indexing");
  }

  async function handleClick() {
    setSubmitting(true);
    setNotice(null);
    setError(null);
    try {
      const status = await startIndexingRun();
      onRunStarted?.(status.id);
    } catch (err) {
      handleIndexingError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <Button onClick={handleClick} disabled={submitting}>
        <RefreshCwIcon data-icon="inline-start" />
        Re-index
      </Button>
      {notice && (
        <Alert role="status">
          <AlertTitle>Indexing in progress</AlertTitle>
          <AlertDescription>{notice}</AlertDescription>
        </Alert>
      )}
      {error && (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Could not start indexing</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
