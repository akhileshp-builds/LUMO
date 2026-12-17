import { StrictMode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ToastContainer } from "../../../components/feedback/ToastContainer";
import { AuthProvider } from "../../../context/AuthContext";
import { ThemeProvider } from "../../../context/ThemeContext";
import { ToastProvider } from "../../../context/ToastContext";
import { AppRoutes } from "../../../routes/AppRoutes";
import { authService } from "../../auth/services/authService";
import { conversationService } from "../../conversations/services/conversationService";
import { messageService } from "../services/messageService";

vi.mock("../../auth/services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../../conversations/services/conversationService", () => ({
  conversationService: {
    listConversations: vi.fn(),
    getConversation: vi.fn(),
    createConversation: vi.fn(),
    updateConversation: vi.fn(),
    deleteConversation: vi.fn(),
  },
}));

vi.mock("../services/messageService", () => ({
  messageService: {
    listMessages: vi.fn(),
    streamMessage: vi.fn(),
    streamRegenerate: vi.fn(),
    streamEditAndResend: vi.fn(),
  },
}));

function renderAuthenticatedApp(initialEntries = ["/"]) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={initialEntries}>
              <AppRoutes />
            </MemoryRouter>
            <ToastContainer />
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

describe("Workspace & Backend Streaming Integration", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    document.documentElement.classList.remove("dark");
    Object.defineProperty(navigator, "clipboard", {
      writable: true,
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
    });

    authService.getCurrentUser.mockResolvedValue({
      user: {
        id: "user-1",
        email: "alex@example.com",
        full_name: "Alex Rivera",
        role: "user",
        account_status: "active",
      },
    });
    conversationService.listConversations.mockResolvedValue({ items: [], pagination: null });
    conversationService.getConversation.mockResolvedValue({
      id: "conv-1",
      title: "PostgreSQL Index Guide",
      isArchived: false,
      isPinned: false,
      lastMessageAt: new Date().toISOString(),
    });
    messageService.listMessages.mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
  });

  it("creates conversation via backend service and streams real-time SSE response", async () => {
    conversationService.createConversation.mockResolvedValue({
      id: "conv-123",
      title: "Help me design a clean, versioned REST API error envelope...",
      isArchived: false,
      isPinned: false,
      lastMessageAt: "2026-12-17T10:00:00Z",
    });

    messageService.streamMessage.mockImplementation(
      async (_convId, { onStart, onDelta, onComplete }) => {
        onStart?.({
          assistant_message_id: "msg-a1",
          model: "claude-sonnet-4-20250514",
          userMessage: {
            id: "msg-u1",
            role: "user",
            content:
              "Help me design a clean, versioned REST API error envelope for a web platform.",
            status: "completed",
            createdAt: "2026-12-17T10:00:00Z",
          },
        });
        onDelta?.({ delta: "## Standardized " });
        onDelta?.({ delta: "Envelope" });
        onComplete?.({
          assistant_message_id: "msg-a1",
          assistantMessage: {
            id: "msg-a1",
            role: "assistant",
            content: "## Standardized Envelope",
            model: "claude-sonnet-4-20250514",
            status: "completed",
            createdAt: "2026-12-17T10:00:02Z",
          },
        });
      }
    );

    renderAuthenticatedApp(["/"]);

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /hello, alex\. what can we build today\?/i })
      ).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /design a rest api contract/i }));

    await waitFor(
      () => {
        expect(screen.getByRole("heading", { name: /standardized envelope/i })).toBeInTheDocument();
      },
      { timeout: 4000 }
    );
  });

  it("supports sidebar search, delete confirmation, mobile drawer, and error retry", async () => {
    conversationService.listConversations.mockImplementation(async ({ archived }) =>
      archived === "true"
        ? { items: [], pagination: null }
        : {
            items: [
              {
                id: "conv-1",
                title: "PostgreSQL Index Guide",
                isArchived: false,
                isPinned: false,
                lastMessageAt: new Date().toISOString(),
              },
            ],
            pagination: null,
          }
    );
    conversationService.deleteConversation.mockResolvedValue({ deleted: true });

    renderAuthenticatedApp(["/chat/conv-1"]);

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "PostgreSQL Index Guide" })).toBeInTheDocument();
    });

    // Search filter + empty miss + clear
    const searchInput = screen.getByLabelText(/search conversations/i);
    fireEvent.change(searchInput, { target: { value: "unknown" } });
    expect(screen.getByText(/no matching conversations/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /clear search/i }));

    // Delete conversation via dropdown + ConfirmDialog
    fireEvent.click(screen.getByRole("button", { name: /actions for postgresql index guide/i }));
    fireEvent.click(screen.getByRole("menuitem", { name: /delete/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^delete$/i }));

    await waitFor(() => {
      expect(screen.getByText(/conversation deleted/i)).toBeInTheDocument();
    });

    // Mobile drawer open & Escape close
    fireEvent.click(screen.getByRole("button", { name: /open navigation menu/i }));
    expect(screen.getByRole("button", { name: /close navigation menu/i })).toBeInTheDocument();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(
      screen.queryByRole("button", { name: /close navigation menu/i })
    ).not.toBeInTheDocument();
  });

  it("does not abort WelcomeScreen initial prompt stream under React StrictMode", async () => {
    conversationService.createConversation.mockResolvedValue({
      id: "conv-strict",
      title: "New Chat",
      isArchived: false,
      isPinned: false,
      lastMessageAt: new Date().toISOString(),
    });

    messageService.streamMessage.mockImplementation(
      async (_convId, { signal, onStart, onDelta, onComplete }) => {
        expect(signal?.aborted).toBe(false);
        onStart?.({
          assistant_message_id: "msg-strict-a1",
          model: "gemini-3.5-flash-lite",
          userMessage: {
            id: "msg-strict-u1",
            role: "user",
            content: "hi",
            status: "completed",
            createdAt: new Date().toISOString(),
          },
        });
        onDelta?.({ delta: "Hello from Gemini!" });
        onComplete?.({
          assistant_message_id: "msg-strict-a1",
          assistantMessage: {
            id: "msg-strict-a1",
            role: "assistant",
            content: "Hello from Gemini!",
            model: "gemini-3.5-flash-lite",
            status: "completed",
            createdAt: new Date().toISOString(),
          },
        });
      }
    );

    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <StrictMode>
        <QueryClientProvider client={queryClient}>
          <ThemeProvider>
            <ToastProvider>
              <AuthProvider>
                <MemoryRouter initialEntries={["/"]}>
                  <AppRoutes />
                </MemoryRouter>
              </AuthProvider>
              <ToastContainer />
            </ToastProvider>
          </ThemeProvider>
        </QueryClientProvider>
      </StrictMode>
    );

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /hello, alex\. what can we build today\?/i })
      ).toBeInTheDocument();
    });

    const composer = screen.getByPlaceholderText(/ask anything or pick a suggested prompt/i);
    fireEvent.change(composer, { target: { value: "hi" } });
    fireEvent.keyDown(composer, { key: "Enter", shiftKey: false });

    await waitFor(() => {
      expect(screen.getByText("Hello from Gemini!")).toBeInTheDocument();
    });
    expect(screen.queryByText(/stopped/i)).not.toBeInTheDocument();
  });
});
