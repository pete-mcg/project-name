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

export function IndexingStatus({ refreshKey = 0, pollIntervalMs = 2000 }: IndexingStatusProps) {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const run = await getCurrentIndexingRun();
        const needsCount = run === null || run.status !== "running";
        const documentCount = needsCount ? await getDocumentCount() : null;
        if (cancelled) return;
        setState({ kind: "ready", run, documentCount });
        if (run?.status === "running") {
          // Poll only while a run is active; 2s keeps local UI fresh without noisy requests.
          timer = setTimeout(load, pollIntervalMs);
        }
      } catch (err) {
        if (cancelled) return;
        setState({
          kind: "error",
          message: err instanceof Error ? err.message : "Failed to load indexing status",
        });
      }
    }

    setState({ kind: "loading" });
    void load();

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [refreshKey, pollIntervalMs]);

  if (state.kind === "loading") {
    return <p className="text-sm text-muted-foreground">Loading indexing status...</p>;
  }

  if (state.kind === "error") {
    return (
      <Alert role="alert">
        <AlertTitle>Could not load indexing status</AlertTitle>
        <AlertDescription>{state.message}</AlertDescription>
      </Alert>
    );
  }

  const { run, documentCount } = state;

  if (!run) {
    return (
      <div className="flex flex-col gap-2 text-sm">
        <p>No indexing runs yet.</p>
        <p className="text-muted-foreground">Queryable documents: {documentCount?.count ?? 0}</p>
      </div>
    );
  }

  if (run.status === "failed") {
    return (
      <Alert variant="destructive" role="alert">
        <AlertTitle>Indexing did not finish</AlertTitle>
        <AlertDescription>
          <p>{run.error_reason ?? "Indexing did not finish."}</p>
          <p>Fix the problem, then run indexing again. Partial progress was discarded.</p>
        </AlertDescription>
      </Alert>
    );
  }

  if (run.status === "running") {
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
