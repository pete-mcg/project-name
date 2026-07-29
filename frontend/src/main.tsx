import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@app/index";
import "@app/styles/globals.css";

const root = document.getElementById("root");
if (root === null) throw new Error("Root element is missing.");

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
