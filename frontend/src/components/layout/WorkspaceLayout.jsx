import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Outlet, useLocation, useParams } from "react-router-dom";
import { useTheme } from "../../context/ThemeContext";
import { Sidebar } from "../../features/conversations/components/Sidebar";
import { useConversations } from "../../features/conversations/hooks/useConversations";
import { settingsService } from "../../features/settings/services/settingsService";
import { TopBar } from "./TopBar";

export function WorkspaceLayout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const { conversationId } = useParams();
  const location = useLocation();
  const conversationsApi = useConversations();
  const { setTheme } = useTheme();
  const hasSyncedServerThemeRef = useRef(false);

  const { data: userSettings } = useQuery({
    queryKey: ["user-settings"],
    queryFn: settingsService.getSettings,
    retry: false,
    staleTime: 60000,
  });

  useEffect(() => {
    if (userSettings?.theme && !hasSyncedServerThemeRef.current) {
      hasSyncedServerThemeRef.current = true;
      setTheme(userSettings.theme);
    }
  }, [setTheme, userSettings?.theme]);

  useEffect(() => {
    if (!mobileDrawerOpen) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setMobileDrawerOpen(false);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [mobileDrawerOpen]);

  let topBarTitle = "New Chat";
  if (conversationId) {
    const active = conversationsApi.conversations.find((c) => c.id === conversationId);
    topBarTitle = active?.title || "Conversation";
  } else if (location.pathname === "/history") {
    topBarTitle = "Conversation History";
  } else if (location.pathname === "/profile") {
    topBarTitle = "Profile & Usage";
  } else if (location.pathname === "/settings") {
    topBarTitle = "Settings";
  }

  return (
    <div className="flex h-screen overflow-hidden bg-bg-primary text-text-primary">
      <div className="hidden lg:flex">
        <Sidebar
          conversationsApi={conversationsApi}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
        />
      </div>

      {mobileDrawerOpen ? (
        <div
          className="fixed inset-0 z-50 flex bg-black/50 backdrop-blur-xs lg:hidden"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setMobileDrawerOpen(false);
            }
          }}
        >
          <Sidebar
            conversationsApi={conversationsApi}
            mobileOpen
            onCloseMobile={() => setMobileDrawerOpen(false)}
          />
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar title={topBarTitle} onOpenMobileMenu={() => setMobileDrawerOpen(true)} />
        <main className="lumo-scrollbar flex-1 overflow-y-auto">
          <Outlet context={{ conversationsApi }} />
        </main>
      </div>
    </div>
  );
}
