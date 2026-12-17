import { AlertCircle, MessageSquareDashed, RotateCcw } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Skeleton } from "../../../components/ui/Skeleton";
import { groupConversationsByDate } from "../utils/groupConversations";
import { ConversationItem } from "./ConversationItem";

export function ConversationList({
  conversations,
  searchQuery,
  collapsed = false,
  isLoading = false,
  error = "",
  hasMore = false,
  isLoadingMore = false,
  onRetry,
  onLoadMore,
  onSelectConversation,
  onRenameClick,
  onTogglePin,
  onToggleArchive,
  onDeleteClick,
}) {
  if (collapsed) {
    return null;
  }

  if (isLoading) {
    return (
      <div className="space-y-2 py-1" aria-label="Loading conversations">
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-5/6" />
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-4/5" />
      </div>
    );
  }

  if (error) {
    return (
      <div
        role="alert"
        className="space-y-2 rounded-xl border border-status-danger/30 bg-status-danger/10 p-3 text-xs text-status-danger"
      >
        <div className="flex items-start gap-2">
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{error}</span>
        </div>
        {onRetry ? (
          <Button variant="secondary" size="sm" onClick={onRetry} className="w-full">
            <RotateCcw className="h-3 w-3" />
            <span>Retry</span>
          </Button>
        ) : null}
      </div>
    );
  }

  const active = conversations.filter((conv) => !conv.isArchived);
  const query = searchQuery.trim().toLowerCase();
  const filtered = query
    ? active.filter((conv) => conv.title.toLowerCase().includes(query))
    : active;

  if (filtered.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border-subtle px-3 py-6 text-center">
        <MessageSquareDashed className="mb-2 h-5 w-5 text-text-muted" />
        <p className="text-xs font-medium text-text-secondary">
          {query ? "No matching conversations" : "No recent conversations"}
        </p>
        <p className="mt-0.5 text-[11px] text-text-muted">
          {query ? "Try another search keyword." : "Start a new chat to begin."}
        </p>
      </div>
    );
  }

  const groups = groupConversationsByDate(filtered, { includePinned: true });

  return (
    <div className="space-y-4">
      {groups.map((group) => (
        <div key={group.label} className="space-y-1">
          <p className="px-2.5 text-[11px] font-semibold uppercase tracking-wider text-text-muted">
            {group.label}
          </p>
          <div className="space-y-0.5">
            {group.items.map((conv) => (
              <ConversationItem
                key={conv.id}
                conversation={conv}
                onSelect={onSelectConversation}
                onRenameClick={onRenameClick}
                onTogglePin={onTogglePin}
                onToggleArchive={onToggleArchive}
                onDeleteClick={onDeleteClick}
              />
            ))}
          </div>
        </div>
      ))}

      {hasMore && !query ? (
        <div className="pt-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={onLoadMore}
            disabled={isLoadingMore}
            className="w-full text-xs"
          >
            {isLoadingMore ? "Loading..." : "Load more"}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
