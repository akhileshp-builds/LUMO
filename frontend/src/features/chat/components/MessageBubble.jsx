import { memo, useState } from "react";
import { AlertCircle, Bot } from "lucide-react";
import { Badge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { Textarea } from "../../../components/ui/Textarea";
import { useToast } from "../../../context/ToastContext";
import { formatDateTime } from "../../../utils/formatDate";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { MessageActions } from "./MessageActions";

export const MessageBubble = memo(function MessageBubble({
  message,
  isBusy = false,
  onEditUserMessage,
  onRegenerate,
  onRetryFailed,
}) {
  const { addToast } = useToast();
  const [copied, setCopied] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [draftContent, setDraftContent] = useState(message.content);

  const isUser = message.role === "user";

  const handleCopy = async () => {
    try {
      await navigator.clipboard?.writeText(message.content);
      setCopied(true);
      addToast({ title: "Message copied to clipboard", variant: "success" });
      setTimeout(() => setCopied(false), 1800);
    } catch {
      addToast({ title: "Unable to copy message", variant: "error" });
    }
  };

  const handleSaveEdit = (event) => {
    event?.preventDefault();
    const trimmed = draftContent.trim();
    if (!trimmed) return;
    setIsEditing(false);
    onEditUserMessage?.(message.id, trimmed);
  };

  if (isUser) {
    return (
      <div className="group flex flex-col items-end gap-1.5">
        {isEditing ? (
          <form onSubmit={handleSaveEdit} className="w-full max-w-[90%] space-y-2 sm:max-w-[75%]">
            <Textarea
              aria-label="Edit message"
              rows={3}
              value={draftContent}
              onChange={(event) => setDraftContent(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Escape") {
                  setIsEditing(false);
                  setDraftContent(message.content);
                }
              }}
              autoFocus
            />
            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setIsEditing(false);
                  setDraftContent(message.content);
                }}
              >
                Cancel
              </Button>
              <Button type="submit" size="sm" disabled={!draftContent.trim() || isBusy}>
                Save & resend
              </Button>
            </div>
          </form>
        ) : (
          <>
            <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-accent px-4 py-2.5 text-sm text-accent-foreground shadow-soft sm:max-w-[75%]">
              <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
            </div>
            <div className="flex items-center gap-2 text-[11px] text-text-muted">
              <span>{formatDateTime(message.createdAt)}</span>
              <div className="opacity-0 transition-opacity group-focus-within:opacity-100 group-hover:opacity-100">
                <MessageActions
                  role="user"
                  status={message.status}
                  copied={copied}
                  disabled={isBusy}
                  onCopy={handleCopy}
                  onEdit={
                    onEditUserMessage
                      ? () => {
                          setDraftContent(message.content);
                          setIsEditing(true);
                        }
                      : undefined
                  }
                />
              </div>
            </div>
          </>
        )}
      </div>
    );
  }

  return (
    <div className="group flex items-start gap-3 sm:gap-4">
      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-bg-elevated text-accent shadow-soft">
        <Bot className="h-4 w-4" />
      </div>

      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-text-primary">Lumo Assistant</span>
          {message.status === "streaming" ? <Badge variant="accent">Streaming</Badge> : null}
          {message.status === "cancelled" ? <Badge variant="warning">Stopped</Badge> : null}
          <span className="text-[11px] text-text-muted">{formatDateTime(message.createdAt)}</span>
        </div>

        {message.status === "failed" ? (
          <div className="flex items-center gap-2 rounded-xl border border-status-danger/30 bg-status-danger/10 p-3 text-sm text-status-danger">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>Response failed to generate.</span>
          </div>
        ) : (
          <div className="relative">
            <MarkdownRenderer content={message.content} />
            {message.status === "streaming" ? (
              <span
                aria-hidden="true"
                className="ml-1 inline-block h-4 w-1.5 animate-pulse rounded-sm bg-accent align-middle"
              />
            ) : null}
          </div>
        )}

        <MessageActions
          role="assistant"
          status={message.status}
          copied={copied}
          disabled={isBusy}
          onCopy={handleCopy}
          onRegenerate={onRegenerate ? () => onRegenerate(message.id) : undefined}
          onRetry={onRetryFailed}
        />
      </div>
    </div>
  );
});
