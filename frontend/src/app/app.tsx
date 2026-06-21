import { useEffect, useState } from "react";
import { Button } from "@shared/ui";
import { ChatPage } from "@pages/chat";
import { SettingsPage } from "@pages/settings";

export function App() {
  const [view, setView] = useState<"chat" | "settings">(() =>
    window.location.pathname === "/settings" ? "settings" : "chat",
  );

  useEffect(() => {
    function handlePopState() {
      setView(window.location.pathname === "/settings" ? "settings" : "chat");
    }
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  function navigate(nextView: "chat" | "settings") {
    const nextPath = nextView === "settings" ? "/settings" : "/chat";
    window.history.pushState(null, "", nextPath);
    setView(nextView);
  }

  return (
    <div className="flex min-h-screen flex-col">
      <nav className="flex gap-2 border-b p-3">
        <Button variant="ghost" onClick={() => navigate("chat")}>
          Chat
        </Button>
        <Button variant="ghost" onClick={() => navigate("settings")}>
          Settings
        </Button>
      </nav>
      {view === "chat" ? <ChatPage /> : <SettingsPage />}
    </div>
  );
}
