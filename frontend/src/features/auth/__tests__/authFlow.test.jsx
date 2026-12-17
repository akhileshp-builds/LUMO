import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../../../context/AuthContext";
import { ThemeProvider } from "../../../context/ThemeContext";
import { ToastProvider } from "../../../context/ToastContext";
import { AppRoutes } from "../../../routes/AppRoutes";
import { authService } from "../services/authService";

vi.mock("../services/authService", () => ({
  authService: {
    initCsrf: vi.fn(),
    register: vi.fn(),
    login: vi.fn(),
    logout: vi.fn(),
    refreshSession: vi.fn(),
    getCurrentUser: vi.fn(),
    requestPasswordReset: vi.fn(),
    confirmPasswordReset: vi.fn(),
  },
}));

vi.mock("../../../services/apiClient", () => ({
  apiClient: {
    get: vi.fn().mockResolvedValue({
      data: { status: "ok", database: "connected", version: "v1" },
    }),
  },
  setSessionExpiredHandler: vi.fn(),
  clearCsrfTokenCache: vi.fn(),
  ensureCsrfToken: vi.fn(),
}));

function renderApp(initialEntries = ["/"]) {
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
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

describe("Frontend Authentication Flows", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    authService.getCurrentUser.mockRejectedValue(new Error("Unauthenticated"));
  });

  afterEach(() => {
    cleanup();
  });

  it("redirects unauthenticated users from protected routes to /login", async () => {
    renderApp(["/"]);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
    });
    expect(screen.getByRole("link", { name: /forgot password\?/i })).toHaveAttribute(
      "href",
      "/forgot-password"
    );
  });

  it("toggles password visibility, handles invalid login, and redirects on success", async () => {
    renderApp(["/login"]);

    await waitFor(() => {
      expect(screen.getByLabelText(/^password$/i)).toBeInTheDocument();
    });

    const passwordInput = screen.getByLabelText(/^password$/i);
    expect(passwordInput).toHaveAttribute("type", "password");

    fireEvent.click(screen.getByRole("button", { name: /show password/i }));
    expect(passwordInput).toHaveAttribute("type", "text");

    fireEvent.click(screen.getByRole("button", { name: /hide password/i }));
    expect(passwordInput).toHaveAttribute("type", "password");

    // Failed login
    authService.login.mockRejectedValueOnce(new Error("Invalid email or password."));
    fireEvent.change(screen.getByLabelText(/^email$/i), {
      target: { value: "alex@example.com" },
    });
    fireEvent.change(passwordInput, { target: { value: "WrongPass1!" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Invalid email or password.");
    });

    // Successful login
    authService.login.mockResolvedValueOnce({
      user: {
        id: "user-1",
        email: "alex@example.com",
        full_name: "Alex Rivera",
        role: "user",
        account_status: "active",
      },
    });
    fireEvent.change(passwordInput, { target: { value: "StrongPassword123!" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /hello, alex\. what can we build today\?/i })
      ).toBeInTheDocument();
    });

    // No tokens stored in localStorage
    expect(localStorage.getItem("access_token")).toBeNull();
    expect(localStorage.getItem("refresh_token")).toBeNull();

    // Logout via profile dropdown returns to login page
    authService.logout.mockResolvedValueOnce({ logged_out: true });
    fireEvent.click(screen.getByRole("button", { name: /user profile menu/i }));
    fireEvent.click(screen.getByRole("menuitem", { name: /sign out/i }));

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
    });
  });

  it("validates signup fields and registers a new user", async () => {
    renderApp(["/signup"]);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /create your account/i })).toBeInTheDocument();
    });

    // Invalid email + weak password + mismatch
    fireEvent.change(screen.getByLabelText(/full name/i), { target: { value: "Alex Rivera" } });
    fireEvent.change(screen.getByLabelText(/^email$/i), { target: { value: "bad-email" } });
    fireEvent.change(screen.getByLabelText(/^password$/i), { target: { value: "123" } });
    fireEvent.change(screen.getByLabelText(/confirm password/i), { target: { value: "456" } });
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(screen.getByText(/enter a valid email address/i)).toBeInTheDocument();
      expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument();
      expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
    });

    // Valid signup
    authService.register.mockResolvedValueOnce({
      user: {
        id: "user-2",
        email: "alex@example.com",
        full_name: "Alex Rivera",
        role: "user",
        account_status: "active",
      },
    });
    fireEvent.change(screen.getByLabelText(/^email$/i), {
      target: { value: "alex@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.change(screen.getByLabelText(/confirm password/i), {
      target: { value: "StrongPassword123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /hello, alex\. what can we build today\?/i })
      ).toBeInTheDocument();
    });
  });

  it("handles forgot password and reset password confirmation", async () => {
    authService.requestPasswordReset.mockResolvedValueOnce({
      message: "If an account exists for that email, a password reset link has been sent.",
    });

    renderApp(["/forgot-password"]);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /forgot your password\?/i })).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/^email$/i), {
      target: { value: "alex@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: /send reset link/i }));

    await waitFor(() => {
      expect(screen.getByRole("status")).toHaveTextContent(/if an account exists for that email/i);
    });
  });

  it("handles reset password with valid query params", async () => {
    authService.confirmPasswordReset.mockResolvedValueOnce({
      message: "Your password has been reset successfully.",
    });

    renderApp(["/reset-password?uid=abc&token=xyz"]);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /set a new password/i })).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/^new password$/i), {
      target: { value: "NewStrongPassword456!" },
    });
    fireEvent.change(screen.getByLabelText(/confirm new password/i), {
      target: { value: "NewStrongPassword456!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /reset password/i }));

    await waitFor(() => {
      expect(screen.getByRole("status")).toHaveTextContent(/password has been reset/i);
    });
  });
});
