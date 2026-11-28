import { useEffect, useState } from "react";
import { cn } from "@/shared/lib/cn";
import { fetchGreeting } from "../api/fetch-greeting";

type GreetingState =
  | { status: "loading" }
  | { status: "success"; message: string }
  | { status: "error" };

export function HomePage() {
  const [state, setState] = useState<GreetingState>({ status: "loading" });

  useEffect(() => {
    fetchGreeting().then(
      ({ message }) => setState({ message, status: "success" }),
      () => setState({ status: "error" }),
    );
  }, []);

  const statusClassName = cn("text-lg", state.status === "loading" && "text-muted-foreground");

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-3xl font-semibold">Project Name</h1>
      {state.status === "loading" && <output className={statusClassName}>Loading greeting…</output>}
      {state.status === "success" && <output className={statusClassName}>{state.message}</output>}
      {state.status === "error" && (
        <p className={statusClassName} role="alert">
          Unable to load greeting.
        </p>
      )}
    </main>
  );
}
