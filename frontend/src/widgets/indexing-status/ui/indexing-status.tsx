import { useEffect, useState } from "react";
import { Alert, AlertDescription, AlertTitle, Progress } from "@shared/ui";
import {
  getCurrentIndexingRun,
  getDocumentCount,
  type DocumentCountResponse,
  type IndexingRunStatus,
} from "@shared/api";

export type IndexingStatusProps = {
  refreshKey?: number;
  pollIntervalMs?: number;
};

type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; run: IndexingRunStatus | null; documentCount: DocumentCountResponse | null }
  | { kind: "error"; message: string };

async function getIndexingState(): Promise<Extract<LoadState, { kind: "ready" }>> {
  const run = await getCurrentIndexingRun();
  const documentCount = run?.status === "running" ? null : await getDocumentCount();
  return { kind: "ready", run, documentCount };
}

function getLoadErrorMessage(err: unknown) {
  return err instanceof Error ? err.message : "Failed to load indexing status";
}

function scheduleNextLoad(run: IndexingRunStatus | null, load: () => void, pollIntervalMs: number) {
  if (run?.status !== "running") return undefined;
  // Poll only while a run is active; 2s keeps local UI fresh without noisy requests.
  return setTimeout(load, pollIntervalMs);
}

function LoadingStatus() {
  return <p className="text-sm text-muted-foreground">Loading indexing status...</p>;
}

function ErrorStatus({ message }: { message: string }) {
  return (
    <Alert role="alert">
      <AlertTitle>Could not load indexing status</AlertTitle>
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  );
}

function EmptyRunStatus({ documentCount }: { documentCount: DocumentCountResponse | null }) {
  return (
    <div className="flex flex-col gap-2 text-sm">
      <p>No indexing runs yet.</p>
      <p className="text-muted-foreground">Queryable documents: {documentCount?.count ?? 0}</p>
    </div>
  );
}

function FailedRunStatus({ run }: { run: IndexingRunStatus }) {
  return (
    <Alert variant="destructive" role="alert">
      <AlertTitle>Indexing did not finish</AlertTitle>
      <AlertDescription>
        <p>{run.errorReason ?? "Indexing did not finish."}</p>
        <p>Fix the problem, then run indexing again. Partial progress was discarded.</p>
      </AlertDescription>
    </Alert>
  );
}

function RunningRunStatus({ run }: { run: IndexingRunStatus }) {
  const progress = run.total === 0 ? 0 : Math.round((run.processed / run.total) * 100);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between text-sm">
        <span>Indexing in progress</span>
        <span>{`${run.processed} / ${run.total}`}</span>
      </div>
      <Progress value={progress} />
    </div>
  );
}

function CompletedRunStatus({
  run,
  documentCount,
}: {
  run: IndexingRunStatus;
  documentCount: DocumentCountResponse | null;
}) {
  const count = documentCount?.count ?? 0;
  return (
    <div className="flex flex-col gap-2 text-sm">
      {run.total === 0 && <p>No supported files found yet.</p>}
      <p>Indexed files: {run.processed}</p>
      <p>Skipped files: {run.skipped}</p>
      <p>Queryable documents: {count}</p>
    </div>
  );
}

function ReadyStatus({ run, documentCount }: Extract<LoadState, { kind: "ready" }>) {
  if (!run) return <EmptyRunStatus documentCount={documentCount} />;
  if (run.status === "failed") return <FailedRunStatus run={run} />;
  if (run.status === "running") return <RunningRunStatus run={run} />;
  return <CompletedRunStatus run={run} documentCount={documentCount} />;
}

function IndexingStatusContent({ state }: { state: LoadState }) {
  switch (state.kind) {
    case "loading":
      return <LoadingStatus />;
    case "error":
      return <ErrorStatus message={state.message} />;
    case "ready":
      return <ReadyStatus run={state.run} documentCount={state.documentCount} kind="ready" />;
  }
}

export function IndexingStatus({ refreshKey = 0, pollIntervalMs = 2000 }: IndexingStatusProps) {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const nextState = await getIndexingState();
        if (cancelled) return;
        setState(nextState);
        timer = scheduleNextLoad(nextState.run, load, pollIntervalMs);
      } catch (err) {
        if (cancelled) return;
        setState({ kind: "error", message: getLoadErrorMessage(err) });
      }
    }

    setState({ kind: "loading" });
    void load();

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [refreshKey, pollIntervalMs]);

  return <IndexingStatusContent state={state} />;
}
