export function Badge({ children, variant = "neutral", className = "" }) {
  const variants = {
    neutral: "bg-bg-secondary text-text-secondary border-border-subtle",
    accent: "bg-accent-soft text-accent border-accent/20 dark:text-blue-200",
    success: "bg-status-success/10 text-status-success border-status-success/20",
    warning: "bg-status-warning/10 text-status-warning border-status-warning/20",
    danger: "bg-status-danger/10 text-status-danger border-status-danger/20",
  };

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${variants[variant] || variants.neutral} ${className}`}
    >
      {children}
    </span>
  );
}
