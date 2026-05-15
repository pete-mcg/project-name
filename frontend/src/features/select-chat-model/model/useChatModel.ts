import { useCallback, useEffect, useState } from "react";
import {
  getAvailableChatModels,
  getChatModel,
  updateChatModel,
  type ChatModelResponse,
} from "@shared/api";

export type ChatModelState =
  | { status: "loading" }
  | { status: "ready"; available: string[]; selected: string; startCommand: string }
  | { status: "no-models"; startCommand: string }
  | { status: "unreachable"; startCommand: string }
  | { status: "error"; message: string };

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Could not load chat models.";
}

export function useChatModel() {
  const [state, setState] = useState<ChatModelState>({ status: "loading" });

  const refresh = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const [available, selected]: [
        Awaited<ReturnType<typeof getAvailableChatModels>>,
        ChatModelResponse,
      ] = await Promise.all([getAvailableChatModels(), getChatModel()]);
      if (!available.reachable) {
        setState({ status: "unreachable", startCommand: available.start_command });
        return;
      }
      if (available.models.length === 0) {
        setState({ status: "no-models", startCommand: available.start_command });
        return;
      }
      setState({
        status: "ready",
        available: available.models,
        selected: selected.name,
        startCommand: available.start_command,
      });
    } catch (error) {
      setState({ status: "error", message: errorMessage(error) });
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const select = useCallback(async (name: string): Promise<Error | null> => {
    try {
      const selected = await updateChatModel(name);
      setState((current) =>
        current.status === "ready" ? { ...current, selected: selected.name } : current,
      );
      return null;
    } catch (error) {
      return error instanceof Error ? error : new Error("Could not select chat model.");
    }
  }, []);

  return { state, refresh, select };
}
