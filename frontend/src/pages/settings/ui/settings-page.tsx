import { useEffect, useState } from "react";
import { Button, Alert, AlertTitle, AlertDescription } from "@shared/ui";
import { listFolders } from "@shared/api";
import type { Folder } from "@entities/folder";
import { AddFolderDialog } from "@features/add-folder";
import { FolderList } from "@features/list-folders";
import { ReindexButton } from "@features/reindex";
import { ChatModelPicker, useChatModel } from "@features/select-chat-model";
import { IndexingStatus } from "@widgets/indexing-status";

export function SettingsPage() {
  const [folders, setFolders] = useState<Folder[]>([]);
  const [recoveryFailed, setRecoveryFailed] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [indexingRefreshKey, setIndexingRefreshKey] = useState(0);
  const [selectError, setSelectError] = useState<string | null>(null);
  const chatModel = useChatModel();

  useEffect(() => {
    let cancelled = false;
    listFolders()
      .then((res) => {
        if (cancelled) return;
        setFolders(res.folders);
        setRecoveryFailed(res.recoveryFailed);
      })
      .catch((err) => {
        if (cancelled) return;
        setLoadError(err instanceof Error ? err.message : "Failed to load folders");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (chatModel.state.status !== "ready") return;
    if (window.location.hash !== "#chat-model-picker") return;
    document.getElementById("chat-model-picker")?.scrollIntoView();
  }, [chatModel.state.status]);

  async function handleSelectModel(name: string) {
    setSelectError(null);
    const error = await chatModel.select(name);
    setSelectError(error?.message ?? null);
  }

  return (
    <main className="flex flex-col gap-4 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Settings</h1>
        <Button onClick={() => setDialogOpen(true)}>Add folder</Button>
      </header>

      {loadError && (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Could not load folders</AlertTitle>
          <AlertDescription>{loadError}</AlertDescription>
        </Alert>
      )}

      {recoveryFailed && (
        <div
          role="status"
          className="rounded border border-yellow-500/30 bg-yellow-500/10 p-3 text-sm"
        >
          Previous folder settings could not be recovered.
        </div>
      )}

      <FolderList
        folders={folders}
        onRemoved={(id) => setFolders((prev) => prev.filter((f) => f.id !== id))}
      />

      <section className="flex flex-col gap-3">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-lg font-semibold">Indexing</h2>
          <ReindexButton
            onRunStarted={() => setIndexingRefreshKey((prev) => prev + 1)}
            onRunAlreadyRunning={() => setIndexingRefreshKey((prev) => prev + 1)}
          />
        </div>
        <IndexingStatus refreshKey={indexingRefreshKey} />
      </section>

      <section id="chat-model-picker" className="flex flex-col gap-3">
        <ChatModelPicker
          state={chatModel.state}
          onSelect={(name) => void handleSelectModel(name)}
          onRefresh={() => {
            setSelectError(null);
            void chatModel.refresh();
          }}
          selectError={selectError}
        />
      </section>

      <AddFolderDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onAdded={(f) => setFolders((prev) => [...prev, f])}
      />
    </main>
  );
}
