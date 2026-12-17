import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ToastContainer } from "../../../components/feedback/ToastContainer";
import { AuthProvider } from "../../../context/AuthContext";
import { ThemeProvider } from "../../../context/ThemeContext";
import { ToastProvider } from "../../../context/ToastContext";
import { AppRoutes } from "../../../routes/AppRoutes";
import { authService } from "../../auth/services/authService";
import { messageService } from "../../chat/services/messageService";
import { conversationService } from "../services/conversationService";
import { groupConversationsByDate } from "../utils/groupConversations";

vi.mock("../../auth/services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    logout: vi.fn(),
  },
}));

vi.mock("../services/conversationService", () => ({
  conversationService: {
    listConversations: vi.fn(),
    getConversation: vi.fn(),
    createConversation: vi.fn(),
    updateConversation: vi.fn(),
    deleteConversation: vi.fn(),
  },
}));

vi.mock("../../chat/services/messageService", () => ({
  messageService: {
    listMessages: vi.fn(),
    streamMessage: vi.fn(),
    streamRegenerate: vi.fn(),
    streamEditAndResend: vi.fn(),
  },
}));

function renderApp(initialEntries = ["/history"]) {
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

describe("Phase 7 Conversation History Management", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    authService.getCurrentUser.mockResolvedValue({
      user: {
        id: "user-1",
        email: "alex@example.com",
        full_name: "Alex Rivera",
        role: "user",
        account_status: "active",
      },
    });
    messageService.listMessages.mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
  });

  it("groups conversations accurately into Pinned, Today, Yesterday, Previous 7 Days, and Older", () => {
    const ref = new Date("2026-12-17T12:00:00Z");
    const groups = groupConversationsByDate(
      [
        { id: "1", title: "Pinned", isPinned: true, lastMessageAt: "2026-12-01T10:00:00Z" },
        { id: "2", title: "Today", isPinned: false, lastMessageAt: "2026-12-17T10:00:00Z" },
        { id: "3", title: "Yesterday", isPinned: false, lastMessageAt: "2026-12-16T15:00:00Z" },
        { id: "4", title: "Week", isPinned: false, lastMessageAt: "2026-12-12T10:00:00Z" },
        { id: "5", title: "Old", isPinned: false, lastMessageAt: "2026-11-20T10:00:00Z" },
      ],
      { includePinned: true, referenceDate: ref }
    );

    expect(groups.map((g) => g.label)).toEqual([
      "Pinned",
      "Today",
      "Yesterday",
      "Previous 7 Days",
      "Older",
    ]);
  });

  it("handles history date grouping, pagination, rename, archive/restore, delete, and continuation", async () => {
    const todayIso = new Date().toISOString();
    const olderIso = "2026-10-01T10:00:00Z";

    conversationService.listConversations.mockImplementation(async ({ archived, page = 1 }) => {
      if (archived === "true") {
        return {
          items: [
            {
              id: "conv-arch",
              title: "Archived Thread",
              isArchived: true,
              isPinned: false,
              lastMessageAt: olderIso,
            },
          ],
          pagination: { count: 1, page: 1, total_pages: 1, next: null, previous: null },
        };
      }
      if (page === 2) {
        return {
          items: [
            {
              id: "conv-p2",
              title: "Page Two Thread",
              isArchived: false,
              isPinned: false,
              lastMessageAt: olderIso,
            },
          ],
          pagination: { count: 2, page: 2, total_pages: 2, next: null, previous: "/?page=1" },
        };
      }
      return {
        items: [
          {
            id: "conv-1",
            title: "Active Today Thread",
            isArchived: false,
            isPinned: false,
            lastMessageAt: todayIso,
          },
        ],
        pagination: { count: 2, page: 1, total_pages: 2, next: "/?page=2", previous: null },
      };
    });

    conversationService.updateConversation.mockResolvedValue({
      id: "conv-1",
      title: "Renamed History Thread",
      isArchived: false,
      isPinned: false,
      lastMessageAt: todayIso,
    });
    conversationService.deleteConversation.mockResolvedValue({ deleted: true });
    conversationService.getConversation.mockResolvedValue({
      id: "conv-arch",
      title: "Archived Thread",
      isArchived: true,
      isPinned: false,
      lastMessageAt: olderIso,
    });
    messageService.listMessages.mockResolvedValue([
      {
        id: "m1",
        role: "user",
        content: "Persisted question",
        status: "completed",
        createdAt: olderIso,
      },
    ]);

    renderApp(["/history"]);

    await waitFor(() => {
      expect(screen.getAllByText("Active Today Thread").length).toBeGreaterThan(0);
    });
    expect(screen.getAllByText("Today").length).toBeGreaterThan(0);

    // Pagination Next -> Page 2
    fireEvent.click(screen.getByRole("button", { name: /next/i }));
    await waitFor(() => {
      expect(screen.getByText("Page Two Thread")).toBeInTheDocument();
    });

    // Previous back to Page 1
    fireEvent.click(screen.getByRole("button", { name: /previous/i }));
    await waitFor(() => {
      expect(screen.getAllByText("Active Today Thread").length).toBeGreaterThan(0);
    });

    // Rename
    fireEvent.click(screen.getByRole("button", { name: /rename active today thread/i }));
    const renameInput = screen.getByLabelText(/^title$/i);
    fireEvent.change(renameInput, { target: { value: "Renamed History Thread" } });
    fireEvent.click(screen.getByRole("button", { name: /save title/i }));
    await waitFor(() => {
      expect(conversationService.updateConversation).toHaveBeenCalledWith("conv-1", {
        title: "Renamed History Thread",
      });
    });

    // Delete with confirmation dialog
    fireEvent.click(screen.getByRole("button", { name: /delete active today thread/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^delete$/i }));
    await waitFor(() => {
      expect(conversationService.deleteConversation).toHaveBeenCalledWith("conv-1");
    });

    // Switch to Archived tab -> Restore & Continue
    fireEvent.click(screen.getByRole("button", { name: /^archived$/i }));
    await waitFor(() => {
      expect(screen.getByText("Archived Thread")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /restore/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /continue/i }));
    await waitFor(() => {
      expect(screen.getByText("Persisted question")).toBeInTheDocument();
    });
  });

  it("renders error state with retry and empty state cleanly", async () => {
    conversationService.listConversations
      .mockRejectedValueOnce(new Error("Database offline"))
      .mockResolvedValue({ items: [], pagination: { count: 0, page: 1, total_pages: 1 } });

    renderApp(["/history"]);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/database offline/i);
    });

    fireEvent.click(screen.getByRole("button", { name: /^retry$/i }));
    await waitFor(() => {
      expect(screen.getByText(/no conversations yet/i)).toBeInTheDocument();
    });
  });
});
