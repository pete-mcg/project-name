import { useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";
import { fetchHealth } from "@shared/api";
import { Button } from "@shared/ui";

type Status = "pending" | "ok" | "unreachable";

export function HomePage() {
  const [status, setStatus] = useState<Status>("pending");
  const mounted = useRef(true);

  const runCheck = useCallback(() => {
    setStatus("pending");
    fetchHealth()
      .then((r) => {
        if (mounted.current) setStatus(r.status === "ok" ? "ok" : "unreachable");
      })
      .catch(() => {
        if (mounted.current) setStatus("unreachable");
      });
  }, []);

  useEffect(() => {
    mounted.current = true;
    runCheck();
    return () => {
      mounted.current = false;
    };
  }, [runCheck]);

  const label =
    status === "pending"
      ? "Backend: checking..."
      : status === "ok"
        ? "Backend: ok"
        : "Backend: unreachable";

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6">
      <p className="text-lg font-medium">{label}</p>
      <Button variant="outline" onClick={runCheck}>
        <RefreshCw />
        Retry
      </Button>
    </main>
  );
}
