import { Bot } from "lucide-react";

export function StreamingIndicator() {
  return (
    <div role="status" className="flex items-start gap-3 sm:gap-4">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-bg-elevated text-accent shadow-soft">
        <Bot className="h-4 w-4" />
      </div>
      <div className="flex items-center gap-2 rounded-2xl border border-border-subtle bg-bg-elevated px-4 py-2.5 shadow-soft">
        <div className="flex items-center gap-1">
          <span className="h-2 w-2 animate-bounce rounded-full bg-accent [animation-delay:-0.2s]" />
          <span className="h-2 w-2 animate-bounce rounded-full bg-accent [animation-delay:-0.1s]" />
          <span className="h-2 w-2 animate-bounce rounded-full bg-accent" />
        </div>
        <span className="text-xs font-medium text-text-secondary">
          Generating UI preview response...
        </span>
      </div>
    </div>
  );
}
