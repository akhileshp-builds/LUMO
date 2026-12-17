import { useQueryClient } from "@tanstack/react-query";
import { LogOut, Menu, Moon, Settings, Sun, User } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useTheme } from "../../context/ThemeContext";
import { useAuth } from "../../features/auth/hooks/useAuth";
import { settingsService } from "../../features/settings/services/settingsService";
import { Avatar } from "../ui/Avatar";
import { Button } from "../ui/Button";
import { Dropdown } from "../ui/Dropdown";

export function TopBar({ title = "New Chat", onOpenMobileMenu }) {
  const { theme, setTheme } = useTheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const toggleTheme = () => {
    const nextTheme = theme === "dark" ? "light" : "dark";
    setTheme(nextTheme);
    settingsService
      .updateSettings({ theme: nextTheme })
      .then((updated) => {
        queryClient.setQueryData(["user-settings"], updated);
      })
      .catch(() => {});
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-border-subtle bg-bg-elevated/90 px-4 backdrop-blur-sm sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </Button>

        <span className="truncate text-sm font-semibold text-text-primary sm:text-base">
          {title}
        </span>
      </div>

      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label="Toggle color theme"
          title="Toggle color theme"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>

        <Dropdown
          align="right"
          trigger={({ open }) => (
            <button
              type="button"
              aria-label="User profile menu"
              aria-expanded={open}
              className="flex items-center gap-2 rounded-full border border-border-subtle bg-bg-primary p-1 pr-2.5 transition-colors hover:bg-bg-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              <Avatar name={user?.full_name || user?.email} size="sm" />
              <span className="hidden max-w-[140px] truncate text-xs font-medium text-text-primary sm:inline">
                {user?.full_name || user?.email}
              </span>
            </button>
          )}
          items={[
            {
              label: "Profile",
              icon: User,
              onClick: () => navigate("/profile"),
            },
            {
              label: "Settings",
              icon: Settings,
              onClick: () => navigate("/settings"),
            },
            { divider: true },
            {
              label: "Sign out",
              icon: LogOut,
              danger: true,
              onClick: handleLogout,
            },
          ]}
        />
      </div>
    </header>
  );
}
