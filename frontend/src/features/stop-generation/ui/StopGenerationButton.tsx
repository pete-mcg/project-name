import { Square } from "lucide-react";
import { Button } from "@shared/ui";

type StopGenerationButtonProps = {
  visible: boolean;
  disabled?: boolean;
  onStop: () => void;
};

export function StopGenerationButton({
  visible,
  disabled = false,
  onStop,
}: StopGenerationButtonProps) {
  if (!visible) return null;

  return (
    <Button type="button" variant="outline" size="sm" disabled={disabled} onClick={onStop}>
      <Square data-icon="inline-start" />
      Stop
    </Button>
  );
}
