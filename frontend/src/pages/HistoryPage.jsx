import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  Archive,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  History as HistoryIcon,
  MessageSquare,
  Pencil,
  RotateCcw,
  Search,
  Trash2,
} from "lucide-react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { EmptyState } from "../components/feedback/EmptyState";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { useToast } from "../context/ToastContext";
import { conversationService } from "../features/conversations/services/conversationService";
import { groupConversationsByDate } from "../features/conversations/utils/groupConversations";
import { useDebounce } from "../hooks/useDebounce";
import { formatDateTime } from "../utils/formatDate";

const HISTORY_PAGE_SIZE = 10;

export function HistoryPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const queryClient = useQueryClient();
  const { conversationsApi } = useOutletContext();

  const [tab, setTab] = useState("all");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [renameTarget, setRenameTarget] = useState(null);
  const [renameValue, setRenameValue] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);

  const debouncedQuery = useDebounce(query, 250);
  const archivedFilter = tab === "active" ? "false" : tab === "archived" ? "true" : "all";

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["conversation-history", archivedFilter, debouncedQuery, page],
    queryFn: () =>
      conversationService.listConversations({
        archived: archivedFilter,
        search: debouncedQuery,
        page,
        pageSize: HISTORY_PAGE_SIZE,
      }),
    retry: false,
  });

  const items = data?.items || [];
  const pagination = data?.pagination || null;
  const groups = groupConversationsByDate(items, { includePinned: false });

  const invalidateHistory = async () => {
    await queryClient.invalidateQueries({ queryKey: ["conversation-history"] });
  };

  const handleTabChange = (nextTab) => {
    setTab(nextTab);
    setPage(1);
  };

  const handleSearchChange = (event) => {
    setQuery(event.target.value);
    setPage(1);
  };

  const handleRenameSubmit = async (event) => {
    event.preventDefault();
    if (!renameTarget || !renameValue.trim()) return;
    await conversationsApi.renameConversation(renameTarget.id, renameValue);
    await invalidateHistory();
    addToast({ title: "Conversation renamed", variant: "success" });
    setRenameTarget(null);
  };

  const handleToggleArchive = async (conv) => {
    await conversationsApi.toggleArchiveConversation(conv.id, conv.isArchived);
    await invalidateHistory();
    addToast({
      title: conv.isArchived ? "Conversation restored" : "Conversation archived",
      variant: "info",
    });
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    await conversationsApi.deleteConversation(deleteTarget.id);
    await invalidateHistory();
    addToast({ title: "Conversation deleted", variant: "success" });
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-text-primary">Conversation History</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Search, continue, rename, archive, restore, or delete your conversations.
          </p>
        </div>
        {pagination ? <Badge variant="neutral">{pagination.count} total</Badge> : null}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-1.5 rounded-xl border border-border-subtle bg-bg-elevated p-1">
          {[
            { id: "all", label: "All" },
            { id: "active", label: "Active" },
            { id: "archived", label: "Archived" },
          ].map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => handleTabChange(item.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                tab === item.id
                  ? "bg-accent text-accent-foreground"
                  : "text-text-secondary hover:bg-bg-secondary hover:text-text-primary"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted" />
          <input
            type="search"
            value={query}
            onChange={handleSearchChange}
            placeholder="Search history..."
            aria-label="Search conversation history"
            className="w-full rounded-xl border border-border-strong bg-bg-elevated py-2 pl-9 pr-3 text-sm text-text-primary placeholder:text-text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3" aria-label="Loading conversation history">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      ) : isError ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-status-danger/30 bg-status-danger/10 p-4 text-sm text-status-danger"
        >
          <div className="flex items-center gap-2.5">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error?.message || "Failed to load conversation history."}</span>
          </div>
          <Button variant="secondary" size="sm" onClick={() => refetch()}>
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </Button>
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={HistoryIcon}
          title={debouncedQuery ? "No matching conversations" : "No conversations yet"}
          description={
            debouncedQuery
              ? "Try a different search keyword or switch tabs."
              : "Start a new chat from the sidebar or welcome screen to build your history."
          }
        />
      ) : (
        <div className="space-y-6">
          {groups.map((group) => (
            <section key={group.label} className="space-y-2.5">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-text-muted">
                {group.label}
              </h2>
              <div className="space-y-2.5">
                {group.items.map((conv) => (
                  <Card
                    key={conv.id}
                    className="flex flex-wrap items-center justify-between gap-4 p-4"
                  >
                    <button
                      type="button"
                      onClick={() => navigate(`/chat/${conv.id}`)}
                      className="flex min-w-0 flex-1 items-center gap-3 text-left"
                    >
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent-soft text-accent dark:text-blue-200">
                        <MessageSquare className="h-4 w-4" />
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="truncate text-sm font-semibold text-text-primary">
                            {conv.title}
                          </p>
                          {conv.isArchived ? <Badge>Archived</Badge> : null}
                        </div>
                        <p className="text-xs text-text-muted">
                          Updated {formatDateTime(conv.lastMessageAt)}
                        </p>
                      </div>
                    </button>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => navigate(`/chat/${conv.id}`)}
                      >
                        <span>Continue</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Button>

                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => {
                          setRenameTarget(conv);
                          setRenameValue(conv.title);
                        }}
                        aria-label={`Rename ${conv.title}`}
                        title="Rename"
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>

                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => handleToggleArchive(conv)}
                      >
                        <Archive className="h-3.5 w-3.5" />
                        <span>{conv.isArchived ? "Restore" : "Archive"}</span>
                      </Button>

                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setDeleteTarget(conv)}
                        aria-label={`Delete ${conv.title}`}
                        title="Delete"
                        className="text-status-danger hover:bg-status-danger/10 hover:text-status-danger"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          ))}

          {pagination && pagination.total_pages > 1 ? (
            <div className="flex items-center justify-between border-t border-border-subtle pt-4">
              <p className="text-xs text-text-secondary">
                Page {pagination.page} of {pagination.total_pages}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={!pagination.previous}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft className="h-4 w-4" />
                  <span>Previous</span>
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={!pagination.next}
                  onClick={() => setPage((p) => p + 1)}
                >
                  <span>Next</span>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          ) : null}
        </div>
      )}

      <Modal
        open={Boolean(renameTarget)}
        onClose={() => setRenameTarget(null)}
        title="Rename conversation"
        description="Choose a clear, memorable title for this conversation."
      >
        <form onSubmit={handleRenameSubmit} className="space-y-4">
          <Input
            id="history-rename-input"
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
        onConfirm={handleConfirmDelete}
        title="Delete conversation?"
        description={`Are you sure you want to delete "${deleteTarget?.title || ""}"? This cannot be undone.`}
        confirmLabel="Delete"
      />
    </div>
  );
}
