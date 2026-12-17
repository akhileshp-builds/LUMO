import { forwardRef } from "react";

export const Textarea = forwardRef(function Textarea(
  { label, error, className = "", id, ...props },
  ref
) {
  return (
    <div className="space-y-1.5">
      {label ? (
        <label htmlFor={id} className="block text-sm font-medium text-text-primary">
          {label}
        </label>
      ) : null}
      <textarea
        id={id}
        ref={ref}
        className={`w-full rounded-xl border border-border-strong bg-bg-elevated px-3.5 py-2.5 text-sm text-text-primary placeholder:text-text-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
        {...props}
      />
      {error ? <p className="text-xs text-status-danger">{error}</p> : null}
    </div>
  );
});
