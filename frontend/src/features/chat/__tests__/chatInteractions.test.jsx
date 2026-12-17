import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { ThemeProvider } from "../../../context/ThemeContext";
import { ToastProvider } from "../../../context/ToastContext";
import { ToastContainer } from "../../../components/feedback/ToastContainer";
import { ChatComposer } from "../components/ChatComposer";
import { MarkdownRenderer } from "../components/MarkdownRenderer";
import { MessageBubble } from "../components/MessageBubble";
import { MessageList } from "../components/MessageList";

function renderWithProviders(ui) {
  return render(
    <ThemeProvider>
      <ToastProvider>
        {ui}
        <ToastContainer />
      </ToastProvider>
    </ThemeProvider>
  );
}

describe("Phase 5 Chat Interface Interactions", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    Object.defineProperty(navigator, "clipboard", {
      writable: true,
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
    });
  });

  afterEach(() => {
    cleanup();
  });

  it("prevents empty submission and handles Enter vs Shift+Enter and Stop control", () => {
    const onSend = vi.fn();
    const onStop = vi.fn();

    const { rerender } = renderWithProviders(
      <ChatComposer onSend={onSend} onStop={onStop} isStreaming={false} />
    );

    const textarea = screen.getByLabelText(/message input/i);
    const sendBtn = screen.getByRole("button", { name: /send message/i });

    expect(sendBtn).toBeDisabled();

    // Whitespace-only input stays prevented
    fireEvent.change(textarea, { target: { value: "   \n  " } });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: false });
    expect(onSend).not.toHaveBeenCalled();

    // Shift+Enter inserts newline without sending
    fireEvent.change(textarea, { target: { value: "Line 1" } });
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });
    expect(onSend).not.toHaveBeenCalled();

    // Enter sends trimmed message and clears input
    fireEvent.keyDown(textarea, { key: "Enter", shiftKey: false });
    expect(onSend).toHaveBeenCalledWith("Line 1");
    expect(textarea).toHaveValue("");

    // Streaming mode renders Stop button
    rerender(
      <ThemeProvider>
        <ToastProvider>
          <ChatComposer onSend={onSend} onStop={onStop} isStreaming />
        </ToastProvider>
      </ThemeProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /stop generating/i }));
    expect(onStop).toHaveBeenCalledTimes(1);
  });

  it("renders rich Markdown safely with syntax-highlighted code block and copy buttons", async () => {
    const markdown = [
      "# Heading One",
      "",
      "Paragraph with `inlineCode` and [Safe Link](https://example.com) and [Bad XSS](javascript:alert(1)).",
      "",
      "> Architectural quote",
      "",
      "- Item A",
      "- Item B",
      "",
      "| Name | Type |",
      "| :--- | :--- |",
      "| id | UUID |",
      "",
      "```python",
      "def greet(name):",
      "    return f'Hello {name}'",
      "```",
    ].join("\n");

    renderWithProviders(<MarkdownRenderer content={markdown} />);

    expect(screen.getByRole("heading", { name: "Heading One" })).toBeInTheDocument();
    expect(screen.getByText("inlineCode")).toBeInTheDocument();
    expect(screen.getByText("Architectural quote")).toBeInTheDocument();
    expect(screen.getByText("Item A")).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByText("UUID")).toBeInTheDocument();

    const safeLink = screen.getByRole("link", { name: "Safe Link" });
    expect(safeLink).toHaveAttribute("href", "https://example.com");
    expect(safeLink).toHaveAttribute("rel", "noopener noreferrer");

    // Unsafe javascript: link is NOT rendered as a clickable link
    expect(screen.queryByRole("link", { name: "Bad XSS" })).not.toBeInTheDocument();

    // Copy code button works
    fireEvent.click(screen.getByRole("button", { name: /copy code/i }));
    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
        "def greet(name):\n    return f'Hello {name}'"
      );
    });
  });

  it("supports copy, edit user message, regenerate response, and retry failed message", async () => {
    const onEditUserMessage = vi.fn();
    const onRegenerate = vi.fn();
    const onRetryFailed = vi.fn();

    renderWithProviders(
      <div className="space-y-4">
        <MessageBubble
          message={{
            id: "u1",
            role: "user",
            content: "Original prompt",
            status: "completed",
            createdAt: "2026-12-17T10:00:00Z",
          }}
          onEditUserMessage={onEditUserMessage}
        />
        <MessageBubble
          message={{
            id: "a1",
            role: "assistant",
            content: "Assistant reply",
            status: "completed",
            createdAt: "2026-12-17T10:00:02Z",
          }}
          onRegenerate={onRegenerate}
        />
        <MessageBubble
          message={{
            id: "a2",
            role: "assistant",
            content: "",
            status: "failed",
            createdAt: "2026-12-17T10:00:05Z",
          }}
          onRetryFailed={onRetryFailed}
        />
      </div>
    );

    // Edit user message
    fireEvent.click(screen.getByRole("button", { name: /edit message/i }));
    const editBox = screen.getByLabelText(/edit message/i);
    fireEvent.change(editBox, { target: { value: "Updated prompt" } });
    fireEvent.click(screen.getByRole("button", { name: /save & resend/i }));
    expect(onEditUserMessage).toHaveBeenCalledWith("u1", "Updated prompt");

    // Copy & Regenerate assistant message
    const copyButtons = screen.getAllByRole("button", { name: /copy message/i });
    fireEvent.click(copyButtons[1]);
    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith("Assistant reply");
    });

    fireEvent.click(screen.getByRole("button", { name: /regenerate response/i }));
    expect(onRegenerate).toHaveBeenCalledWith("a1");

    // Retry failed message
    fireEvent.click(screen.getByRole("button", { name: /retry failed message/i }));
    expect(onRetryFailed).toHaveBeenCalledTimes(1);
  });

  it("renders loading skeletons, error banner, and scroll-to-bottom control", () => {
    const onScrollToBottom = vi.fn();
    const onRetryError = vi.fn();

    const { rerender } = renderWithProviders(<MessageList isLoading />);
    expect(screen.queryByText(/no messages in this conversation/i)).not.toBeInTheDocument();

    rerender(
      <ThemeProvider>
        <ToastProvider>
          <MessageList
            messages={[
              {
                id: "m1",
                role: "user",
                content: "Hello",
                status: "completed",
                createdAt: "2026-12-17T10:00:00Z",
              },
            ]}
            isAtBottom={false}
            error="Stream interrupted."
            onScrollToBottom={onScrollToBottom}
            onRetryError={onRetryError}
          />
        </ToastProvider>
      </ThemeProvider>
    );

    expect(screen.getByRole("alert")).toHaveTextContent("Stream interrupted.");
    fireEvent.click(screen.getByRole("button", { name: /scroll to bottom/i }));
    expect(onScrollToBottom).toHaveBeenCalledWith("smooth");
  });
});
