import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  Input,
  Label,
  Button,
  Alert,
  AlertTitle,
  AlertDescription,
} from "@shared/ui";
import { addFolder, FolderApiError } from "@shared/api";
import type { Folder } from "@entities/folder";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onAdded: (folder: Folder) => void;
}

export function AddFolderDialog({ open, onOpenChange, onAdded }: Props) {
  const [path, setPath] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorDetail, setErrorDetail] = useState<string | null>(null);

  function reset() {
    setPath("");
    setErrorDetail(null);
    setSubmitting(false);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = path.trim();
    if (!trimmed) return;
    setSubmitting(true);
    setErrorDetail(null);
    try {
      const folder = await addFolder({ path: trimmed });
      onAdded(folder);
      reset();
      onOpenChange(false);
    } catch (err) {
      if (err instanceof FolderApiError) {
        setErrorDetail(err.detail);
      } else {
        setErrorDetail("Unexpected error adding folder.");
      }
      setSubmitting(false);
    }
  }

  const canSubmit = path.trim().length > 0 && !submitting;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add folder</DialogTitle>
          <DialogDescription>Enter an absolute path to a local folder to index.</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="folder-path">Folder path</Label>
            <Input
              id="folder-path"
              value={path}
              onChange={(e) => setPath(e.target.value)}
              placeholder="/absolute/path/to/folder"
              autoFocus
            />
          </div>
          {errorDetail && (
            <Alert variant="destructive" role="alert">
              <AlertTitle>Could not add folder</AlertTitle>
              <AlertDescription>{errorDetail}</AlertDescription>
            </Alert>
          )}
          <DialogFooter>
            <Button type="submit" disabled={!canSubmit}>
              Add
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
