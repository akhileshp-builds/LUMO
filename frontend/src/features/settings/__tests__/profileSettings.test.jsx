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
import { profileService } from "../../profile/services/profileService";
import { settingsService } from "../services/settingsService";

vi.mock("../../auth/services/authService", () => ({
  authService: {
    getCurrentUser: vi.fn(),
    logout: vi.fn(),
    changePassword: vi.fn(),
  },
}));

vi.mock("../../conversations/services/conversationService", () => ({
  conversationService: {
    listConversations: vi.fn(),
  },
}));

vi.mock("../../profile/services/profileService", () => ({
  profileService: {
    getProfile: vi.fn(),
    updateProfile: vi.fn(),
    getUsageSummary: vi.fn(),
  },
}));

vi.mock("../services/settingsService", () => ({
  settingsService: {
    getSettings: vi.fn(),
    updateSettings: vi.fn(),
    listModels: vi.fn(),
  },
}));

function renderApp(initialEntries = ["/profile"]) {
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

describe("Phase 8 Profile & User Settings", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    document.documentElement.classList.remove("dark");

    const baseUser = {
      id: "user-1",
      email: "alex@example.com",
      full_name: "Alex Rivera",
      role: "user",
      account_status: "active",
      created_at: "2026-12-01T10:00:00Z",
    };

    authService.getCurrentUser.mockResolvedValue({ user: baseUser });
    conversationService.listConversations.mockResolvedValue({ items: [], pagination: null });
    profileService.getProfile.mockResolvedValue(baseUser);
    profileService.getUsageSummary.mockResolvedValue({
      total_requests: 3,
      total_input_tokens: 120,
      total_output_tokens: 240,
      estimated_cost_usd: "0.003960",
    });
    settingsService.getSettings.mockResolvedValue({
      preferred_model: "claude-sonnet-4-20250514",
      temperature: "0.70",
      max_tokens: 4096,
      stream_responses: true,
      system_prompt: "Be concise.",
      theme: "dark",
    });
    settingsService.listModels.mockResolvedValue([
      { id: "claude-sonnet-4-20250514", label: "Claude Sonnet 4" },
    ]);
  });

  afterEach(() => {
    cleanup();
  });

  it("displays profile details and updates full_name", async () => {
    profileService.updateProfile.mockResolvedValueOnce({
      id: "user-1",
      email: "alex@example.com",
      full_name: "Alex Updated",
      role: "user",
      account_status: "active",
      created_at: "2026-12-01T10:00:00Z",
    });

    renderApp(["/profile"]);

    await waitFor(() => {
      expect(screen.getByDisplayValue("Alex Rivera")).toBeInTheDocument();
      expect(screen.getByText(/0\.003960/)).toBeInTheDocument();
    });
    expect(screen.getAllByText("alex@example.com").length).toBeGreaterThan(0);

    const fullNameInput = screen.getByLabelText(/full name/i);
    fireEvent.change(fullNameInput, { target: { value: "Alex Updated" } });
    fireEvent.click(screen.getByRole("button", { name: /save profile/i }));

    await waitFor(() => {
      expect(profileService.updateProfile).toHaveBeenCalledWith({ full_name: "Alex Updated" });
      expect(screen.getByText(/profile updated/i)).toBeInTheDocument();
    });
  });

  it("syncs persisted theme, updates settings, changes password, and supports logout", async () => {
    const serverState = {
      preferred_model: "claude-sonnet-4-20250514",
      temperature: "0.70",
      max_tokens: 4096,
      stream_responses: true,
      system_prompt: "Be concise.",
      theme: "dark",
    };
    settingsService.updateSettings.mockImplementation(async (payload) => {
      Object.assign(serverState, payload);
      return { ...serverState };
    });
    authService.changePassword.mockResolvedValueOnce({
      message: "Password changed successfully.",
    });
    authService.logout.mockResolvedValueOnce({ logged_out: true });

    renderApp(["/settings"]);

    // Theme synced from server ("dark") applies .dark class automatically
    await waitFor(() => {
      expect(document.documentElement.classList.contains("dark")).toBe(true);
    });

    // Switch theme to Light -> persists via PATCH /settings/ and updates class
    fireEvent.click(screen.getByRole("button", { name: /^light$/i }));
    await waitFor(() => {
      expect(settingsService.updateSettings).toHaveBeenCalledWith({ theme: "light" });
      expect(document.documentElement.classList.contains("dark")).toBe(false);
    });

    // Update AI preferences
    fireEvent.change(screen.getByLabelText(/max output tokens/i), { target: { value: "2048" } });
    fireEvent.click(screen.getByLabelText(/stream responses/i));
    fireEvent.change(screen.getByLabelText(/default system prompt/i), {
      target: { value: "Updated prompt" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save preferences/i }));

    await waitFor(() => {
      expect(settingsService.updateSettings).toHaveBeenCalledWith(
        expect.objectContaining({
          max_tokens: 2048,
          stream_responses: false,
          system_prompt: "Updated prompt",
          theme: "light",
        })
      );
    });

    // Change password
    fireEvent.change(screen.getByLabelText(/current password/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.change(screen.getByLabelText(/^new password$/i), {
      target: { value: "NewStrongPassword456!" },
    });
    fireEvent.change(screen.getByLabelText(/confirm new password/i), {
      target: { value: "NewStrongPassword456!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /update password/i }));

    await waitFor(() => {
      expect(authService.changePassword).toHaveBeenCalledWith({
        current_password: "StrongPassword123!",
        new_password: "NewStrongPassword456!",
        confirm_password: "NewStrongPassword456!",
      });
      expect(screen.getByText(/password changed/i)).toBeInTheDocument();
    });

    // Sign out from Account Information card
    fireEvent.click(screen.getByRole("button", { name: /sign out/i }));
    await waitFor(() => {
      expect(authService.logout).toHaveBeenCalled();
    });
  });
});
