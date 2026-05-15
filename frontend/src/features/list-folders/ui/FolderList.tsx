import { Button } from "@shared/ui";
import { removeFolder, FolderApiError } from "@shared/api";
import type { Folder } from "@entities/folder";

interface Props {
  folders: Folder[];
  onRemoved: (id: string) => void;
}

export function FolderList({ folders, onRemoved }: Props) {
  if (folders.length === 0) {
    return <p className="text-muted-foreground">No folders configured.</p>;
  }

  async function handleRemove(id: string) {
    try {
      await removeFolder(id);
      onRemoved(id);
    } catch (err) {
      if (err instanceof FolderApiError && err.status === 404) {
        onRemoved(id);
        return;
      }
      console.error("Failed to remove folder", err);
    }
  }

  return (
    <ul className="flex flex-col gap-2">
      {folders.map((f) => (
        <li key={f.id} className="flex items-center justify-between rounded border p-2">
          <span className="font-mono text-sm">{f.path}</span>
          <Button
            size="sm"
            variant="ghost"
            aria-label={`Remove folder ${f.path}`}
            onClick={() => handleRemove(f.id)}
          >
            Remove
          </Button>
        </li>
      ))}
    </ul>
  );
}
