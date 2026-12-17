import { useState } from "react";
import {
  History,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Settings,
  User,
  X,
} from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { Avatar } from "../../../components/ui/Avatar";
import { Button } from "../../../components/ui/Button";
import { ConfirmDialog } from "../../../components/ui/ConfirmDialog";
import { Input } from "../../../components/ui/Input";
import { Modal } from "../../../components/ui/Modal";
import { useToast } from "../../../context/ToastContext";
import { useAuth } from "../../auth/hooks/useAuth";
import { ConversationList } from "./ConversationList";
import { ConversationSearch } from "./ConversationSearch";

export function Sidebar({
  conversationsApi,
  collapsed = false,
  onToggleCollapse,
  mobileOpen = false,
  onCloseMobile,
}) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { addToast } = useToast();
  const {
    conversations,
    hasMore,
    isLoading,
    isLoadingMore,
    error,
    refreshConversations,
    loadMore,
    renameConversation,
    togglePinConversation,
    toggleArchiveConversation,
    deleteConversation,
  } = conversationsApi;

  const [searchQuery, setSearchQuery] = useState("");
  const [renameTarget, setRenameTarget] = useState(null);
  const [renameValue, setRenameValue] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);

  const handleNewChat = () => {
    onCloseMobile?.();
    navigate("/");
  };

  const openRenameModal = (conv) => {
    setRenameTarget(conv);
    setRenameValue(conv.title);
  };

  const submitRename = async (event) => {
    event.preventDefault();
    if (!renameTarget || !renameValue.trim()) return;
    await renameConversation(renameTarget.id, renameValue);
    addToast({ title: "Conversation renamed", variant: "success" });
    setRenameTarget(null);
  };

  const handleTogglePin = async (conv) => {
    await togglePinConversation(conv.id, conv.isPinned);
    addToast({
      title: conv.isPinned ? "Unpinned conversation" : "Pinned to top",
      variant: "info",
    });
  };

  const handleToggleArchive = async (conv) => {
    await toggleArchiveConversation(conv.id, conv.isArchived);
    addToast({
      title: conv.isArchived ? "Conversation restored" : "Conversation archived",
      variant: "info",
    });
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    await deleteConversation(deleteTarget.id);
    addToast({ title: "Conversation deleted", variant: "success" });
    navigate("/");
  };

  const navLinkClasses = ({ isActive }) =>
    `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
      collapsed ? "justify-center" : ""
    } ${
      isActive
        ? "bg-accent-soft text-accent dark:text-blue-200"
        : "text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
    }`;

  const sidebarBody = (
    <aside
      aria-label="Primary sidebar navigation"
      className={`flex h-full flex-col border-r border-border-subtle bg-bg-elevated transition-all duration-200 ${
        collapsed ? "w-[72px]" : "w-72"
      }`}
    >
      <div className="flex h-14 items-center justify-between border-b border-border-subtle px-3">
        <button
          type="button"
          onClick={handleNewChat}
          className={`flex items-center gap-2.5 rounded-lg px-1 py-1 text-left ${
            collapsed ? "mx-auto" : ""
          }`}
        >
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground shadow-soft">
            <MessageSquare className="h-4 w-4" />
          </div>
          {!collapsed ? (
            <span className="text-base font-bold tracking-tight text-text-primary">Lumo</span>
          ) : null}
        </button>

        {!mobileOpen && onToggleCollapse ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={onToggleCollapse}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="hidden lg:inline-flex"
          >
            {collapsed ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <PanelLeftClose className="h-4 w-4" />
            )}
          </Button>
        ) : null}

        {mobileOpen ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="lg:hidden"
          >
            <X className="h-4 w-4" />
          </Button>
        ) : null}
      </div>

      <div className="space-y-3 p-3">
        <Button
          variant="primary"
          onClick={handleNewChat}
          className={collapsed ? "w-full px-0" : "w-full justify-start"}
          aria-label="New Chat"
          title="New Chat"
        >
          <Plus className="h-4 w-4 shrink-0" />
          {!collapsed ? <span>New Chat</span> : null}
        </Button>

        <ConversationSearch value={searchQuery} onChange={setSearchQuery} collapsed={collapsed} />
      </div>

      <div className="lumo-scrollbar flex-1 overflow-y-auto px-3 py-1">
        <ConversationList
          conversations={conversations}
          searchQuery={searchQuery}
          collapsed={collapsed}
          isLoading={isLoading}
          error={error}
          hasMore={hasMore}
          isLoadingMore={isLoadingMore}
          onRetry={() => refreshConversations()}
          onLoadMore={loadMore}
          onSelectConversation={() => onCloseMobile?.()}
          onRenameClick={openRenameModal}
          onTogglePin={handleTogglePin}
          onToggleArchive={handleToggleArchive}
          onDeleteClick={(conv) => setDeleteTarget(conv)}
        />
      </div>

      <div className="space-y-1 border-t border-border-subtle p-3">
        <NavLink to="/history" onClick={onCloseMobile} className={navLinkClasses} title="History">
          <History className="h-4 w-4 shrink-0" />
          {!collapsed ? <span>History</span> : null}
        </NavLink>

        <NavLink to="/profile" onClick={onCloseMobile} className={navLinkClasses} title="Profile">
          <User className="h-4 w-4 shrink-0" />
          {!collapsed ? <span>Profile</span> : null}
        </NavLink>

        <NavLink to="/settings" onClick={onCloseMobile} className={navLinkClasses} title="Settings">
          <Settings className="h-4 w-4 shrink-0" />
          {!collapsed ? <span>Settings</span> : null}
        </NavLink>

        {!collapsed && user ? (
          <div className="mt-2 flex items-center gap-2.5 rounded-xl bg-bg-secondary/70 px-2.5 py-2">
            <Avatar name={user.full_name || user.email} size="sm" />
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-text-primary">
                {user.full_name || "Lumo User"}
              </p>
              <p className="truncate text-[11px] text-text-muted">{user.email}</p>
            </div>
          </div>
        ) : null}
      </div>
    </aside>
  );

  return (
    <>
      {sidebarBody}

      <Modal
        open={Boolean(renameTarget)}
        onClose={() => setRenameTarget(null)}
        title="Rename conversation"
        description="Choose a clear, memorable title for this conversation."
      >
        <form onSubmit={submitRename} className="space-y-4">
          <Input
            id="rename-conversation-input"
            label="Title"
            value={renameValue}
            onChange={(event) => setRenameValue(event.target.value)}
            autoFocus
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setRenameTarget(null)}>
              Cancel
            </Button>
            <Button type="submit" disabled={!renameValue.trim()}>
              Save title
            </Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={confirmDelete}
        title="Delete conversation?"
        description={`This will permanently remove "${deleteTarget?.title || ""}".`}
        confirmLabel="Delete"
        variant="danger"
      />
    </>
  );
}
