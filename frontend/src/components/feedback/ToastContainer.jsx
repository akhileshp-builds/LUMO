import { AlertCircle, CheckCircle2, Info, X, XCircle } from "lucide-react";
import { useToast } from "../../context/ToastContext";

const VARIANT_STYLES = {
  success: {
    icon: CheckCircle2,
    classes: "border-status-success/30 bg-bg-elevated text-status-success",
  },
  error: {
    icon: XCircle,
    classes: "border-status-danger/30 bg-bg-elevated text-status-danger",
  },
  warning: {
    icon: AlertCircle,
    classes: "border-status-warning/30 bg-bg-elevated text-status-warning",
  },
  info: {
    icon: Info,
    classes: "border-border-strong bg-bg-elevated text-accent",
  },
};

export function ToastContainer() {
  const { toasts, removeToast } = useToast();

  if (toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-full max-w-sm flex-col gap-2 px-4 sm:px-0"
    >
      {toasts.map((toast) => {
        const config = VARIANT_STYLES[toast.variant] || VARIANT_STYLES.info;
        const Icon = config.icon;

        return (
          <div
            key={toast.id}
            role="status"
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-floating ${config.classes}`}
          >
            <Icon className="mt-0.5 h-4 w-4 shrink-0" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-text-primary">{toast.title}</p>
              {toast.description ? (
                <p className="mt-0.5 text-xs text-text-secondary">{toast.description}</p>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => removeToast(toast.id)}
              aria-label="Dismiss notification"
              className="rounded-md p-0.5 text-text-muted hover:bg-bg-secondary hover:text-text-primary"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
