import { useState } from "react";
import { Button } from "@shared/ui";
import { HomePage } from "@pages/home";
import { SettingsPage } from "@pages/settings";

export function App() {
  const [view, setView] = useState<"home" | "settings">("home");
  return (
    <div className="flex min-h-screen flex-col">
      <nav className="flex gap-2 border-b p-3">
        <Button variant="ghost" onClick={() => setView("home")}>
          Home
        </Button>
        <Button variant="ghost" onClick={() => setView("settings")}>
          Settings
        </Button>
      </nav>
      {view === "home" ? <HomePage /> : <SettingsPage />}
    </div>
  );
}
