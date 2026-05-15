import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ChatPage } from "../ui/ChatPage";

describe("ChatPage", () => {
  it("renders chat input and message list", () => {
    render(<ChatPage />);
    expect(screen.getByLabelText(/question/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/messages/i)).toBeInTheDocument();
  });
});
