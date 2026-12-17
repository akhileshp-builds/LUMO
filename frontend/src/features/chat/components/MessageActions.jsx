import { Check, Copy, Pencil, RotateCcw } from "lucide-react";

export function MessageActions({
  role,
  status,
  copied = false,
  disabled = false,
  onCopy,
  onEdit,
  onRegenerate,
  onRetry,
}) {
  if (role === "user") {
    return (
      <div className="flex items-center gap-1 text-text-muted">
        <button
          type="button"
          onClick={onCopy}
          aria-label="Copy message"
          className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs transition-colors hover:bg-bg-secondary hover:text-text-primary"
        >
          {copied ? (
            <Check className="h-3.5 w-3.5 text-status-success" />
          ) : (
            <Copy className="h-3.5 w-3.5" />
          )}
          <span className="sr-only sm:not-sr-only">{copied ? "Copied" : "Copy"}</span>
        </button>

        {onEdit ? (
          <button
            type="button"
            disabled={disabled}
            onClick={onEdit}
            aria-label="Edit message"
            className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-xs transition-colors hover:bg-bg-secondary hover:text-text-primary disabled:opacity-50"
          >
            <Pencil className="h-3.5 w-3.5" />
            <span className="sr-only sm:not-sr-only">Edit</span>
          </button>
        ) : null}
      </div>
    );
  }

  return (
    <div className="flex items-center gap-1 pt-1 text-text-muted">
      {status !== "failed" ? (
        <button
          type="button"
          onClick={onCopy}
          aria-label="Copy message"
          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs transition-colors hover:bg-bg-secondary hover:text-text-primary"
        >
          {copied ? (
            <Check className="h-3.5 w-3.5 text-status-success" />
          ) : (
            <Copy className="h-3.5 w-3.5" />
          )}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>
      ) : null}

      {status === "failed" && onRetry ? (
        <button
          type="button"
          disabled={disabled}
          onClick={onRetry}
          aria-label="Retry failed message"
          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-status-danger transition-colors hover:bg-status-danger/10 disabled:opacity-50"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Retry</span>
        </button>
      ) : null}

      {(status === "completed" || status === "cancelled") && onRegenerate ? (
        <button
          type="button"
          disabled={disabled}
          onClick={onRegenerate}
          aria-label="Regenerate response"
          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs transition-colors hover:bg-bg-secondary hover:text-text-primary disabled:opacity-50"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Regenerate</span>
        </button>
      ) : null}
    </div>
  );
}
