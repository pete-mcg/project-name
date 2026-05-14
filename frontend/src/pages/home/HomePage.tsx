import { useEffect, useState } from "react";
import { fetchHealth } from "@shared/api";

type Status = "pending" | "ok" | "unreachable";

export function HomePage() {
  const [status, setStatus] = useState<Status>("pending");

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((r) => {
        if (!cancelled) setStatus(r.status === "ok" ? "ok" : "unreachable");
      })
      .catch(() => {
        if (!cancelled) setStatus("unreachable");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (status === "pending") return <p>Backend: checking…</p>;
  return <p>Backend: {status === "ok" ? "ok" : "unreachable"}</p>;
}
