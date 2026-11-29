import { useEffect, useState } from "react";
import { Button } from "@/shared/ui";
import { RefreshCwIcon } from "lucide-react";
import { cn } from "cn";
import { fetchGreeting } from "../api/fetch-greeting";

type GreetingState =
  | { status: "loading" }
  | { status: "success"; message: string }
  | { status: "error" };

function loadGreeting(setState: (state: GreetingState) => void) {
  fetchGreeting().then(
    ({ message }) => setState({ message, status: "success" }),
    () => setState({ status: "error" }),
  );
}

export function HomePage() {
  const [state, setState] = useState<GreetingState>({ status: "loading" });

  useEffect(() => {
    loadGreeting(setState);
  }, []);

  function handleRefresh() {
    setState({ status: "loading" });
    loadGreeting(setState);
  }

  const isLoading = state.status === "loading";
  const statusClassName = cn("text-lg", isLoading && "text-muted-foreground");

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-3xl font-semibold">Project Name</h1>
      {isLoading && <output className={statusClassName}>Loading greeting…</output>}
      {state.status === "success" && <output className={statusClassName}>{state.message}</output>}
      {state.status === "error" && (
        <p className={statusClassName} role="alert">
          Unable to load greeting.
        </p>
      )}
      <Button disabled={isLoading} onClick={handleRefresh} type="button" variant="outline">
        <RefreshCwIcon data-icon="inline-start" />
        Refresh greeting
      </Button>
    </main>
  );
}
