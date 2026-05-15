import { useEffect, useState } from "react";
import { Button } from "@shared/ui";
import { HomePage } from "@pages/home";
import { SettingsPage } from "@pages/settings";

export function App() {
  const [view, setView] = useState<"home" | "settings">(() =>
    window.location.pathname === "/settings" ? "settings" : "home",
  );

  useEffect(() => {
    function handlePopState() {
      setView(window.location.pathname === "/settings" ? "settings" : "home");
    }
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  function navigate(nextView: "home" | "settings") {
    const nextPath = nextView === "settings" ? "/settings" : "/";
    window.history.pushState(null, "", nextPath);
    setView(nextView);
  }

  return (
    <div className="flex min-h-screen flex-col">
      <nav className="flex gap-2 border-b p-3">
        <Button variant="ghost" onClick={() => navigate("home")}>
          Home
        </Button>
        <Button variant="ghost" onClick={() => navigate("settings")}>
          Settings
        </Button>
      </nav>
      {view === "home" ? <HomePage /> : <SettingsPage />}
    </div>
  );
}
