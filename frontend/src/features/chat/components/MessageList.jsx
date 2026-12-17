import { ArrowDown, MessageSquare } from "lucide-react";
import { EmptyState } from "../../../components/feedback/EmptyState";
import { Skeleton } from "../../../components/ui/Skeleton";
import { ChatErrorBanner } from "./ChatErrorBanner";
import { MessageBubble } from "./MessageBubble";
import { StreamingIndicator } from "./StreamingIndicator";

export function MessageList({
  messages = [],
  isLoading = false,
  isSending = false,
  isStreaming = false,
  error = "",
  scrollContainerRef,
  isAtBottom = true,
  onScroll,
  onScrollToBottom,
  onEditUserMessage,
  onRegenerate,
  onRetryError,
  onDismissError,
}) {
  if (isLoading && messages.length === 0) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-6 px-4 py-6 sm:px-6">
        <Skeleton className="ml-auto h-12 w-2/3" />
        <Skeleton className="h-24 w-4/5" />
        <Skeleton className="ml-auto h-10 w-1/2" />
      </div>
    );
  }

  return (
    <div className="relative flex-1 overflow-hidden">
      <div
        ref={scrollContainerRef}
        onScroll={onScroll}
        className="lumo-scrollbar h-full overflow-y-auto"
      >
        {messages.length === 0 && !isSending && !isStreaming && !error ? (
          <div className="mx-auto flex h-full max-w-2xl items-center justify-center px-4 py-12">
            <EmptyState
              icon={MessageSquare}
              title="No messages in this conversation yet"
              description="Type a prompt below to start chatting."
            />
          </div>
        ) : (
          <div className="mx-auto w-full max-w-3xl space-y-6 px-4 py-6 sm:px-6">
            {messages.map((message) => (
              <MessageBubble
                key={message.id}
                message={message}
                isBusy={isSending || isStreaming}
                onEditUserMessage={onEditUserMessage}
                onRegenerate={onRegenerate}
                onRetryFailed={onRetryError}
              />
            ))}

            {isSending ? <StreamingIndicator /> : null}

            <ChatErrorBanner message={error} onRetry={onRetryError} onDismiss={onDismissError} />
          </div>
        )}
      </div>

      {!isAtBottom && messages.length > 0 ? (
        <button
          type="button"
          onClick={() => onScrollToBottom?.("smooth")}
          aria-label="Scroll to bottom"
          className="absolute bottom-4 left-1/2 flex -translate-x-1/2 items-center gap-1.5 rounded-full border border-border-strong bg-bg-elevated px-3 py-1.5 text-xs font-medium text-text-primary shadow-floating transition-colors hover:bg-bg-secondary"
        >
          <ArrowDown className="h-3.5 w-3.5" />
          <span>Scroll to bottom</span>
        </button>
      ) : null}
    </div>
  );
}
