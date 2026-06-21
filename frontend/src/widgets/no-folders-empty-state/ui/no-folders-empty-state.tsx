import {
  Alert,
  AlertDescription,
  AlertTitle,
  Button,
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@shared/ui";

export interface NoFoldersEmptyStateProps {
  recoveryFailed: boolean;
  onAddFolder: () => void;
}

export function NoFoldersEmptyState({ recoveryFailed, onAddFolder }: NoFoldersEmptyStateProps) {
  return (
    <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-4 p-4">
      {recoveryFailed ? (
        <Alert variant="destructive" role="status" className="max-w-xl">
          <AlertTitle>Folder settings unavailable</AlertTitle>
          <AlertDescription>
            Previous folder settings could not be recovered. Add a folder to continue.
          </AlertDescription>
        </Alert>
      ) : null}
      <Empty className="max-w-xl border">
        <EmptyHeader>
          <EmptyTitle>No folders configured</EmptyTitle>
          <EmptyDescription>
            Add a folder before chatting so local documents can be indexed.
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button type="button" onClick={onAddFolder}>
            Add folder
          </Button>
        </EmptyContent>
      </Empty>
    </div>
  );
}
