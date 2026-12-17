import { LogOut, MessageSquare, Moon, Sun } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useTheme } from "../../context/ThemeContext";
import { useAuth } from "../../features/auth/hooks/useAuth";
import { Button } from "../ui/Button";

export function Header() {
  const { theme, setTheme } = useTheme();
  const { isAuthenticated, user, logout } = useAuth();
  const navigate = useNavigate();

  const toggleTheme = () => {
    setTheme(theme === "dark" ? "light" : "dark");
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="border-b border-border-subtle bg-bg-elevated">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-accent-foreground">
            <MessageSquare className="h-4 w-4" />
          </div>
          <span className="text-base font-semibold tracking-tight text-text-primary">Lumo</span>
          <span className="rounded-md bg-bg-secondary px-2 py-0.5 text-xs font-medium text-text-secondary">
            Phase 3 Auth
          </span>
        </div>

        <div className="flex items-center gap-2">
          {isAuthenticated && user ? (
            <>
              <span className="hidden text-xs font-medium text-text-secondary sm:inline">
                {user.full_name || user.email}
              </span>
              <Button variant="secondary" onClick={handleLogout} className="px-3 py-1.5 text-xs">
                <LogOut className="h-3.5 w-3.5" />
                <span>Sign out</span>
              </Button>
            </>
          ) : null}

          <Button
            variant="ghost"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="px-2.5"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            <span className="hidden text-xs sm:inline">{theme === "dark" ? "Light" : "Dark"}</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
