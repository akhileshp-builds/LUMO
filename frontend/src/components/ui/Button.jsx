export function Button({
  children,
  type = "button",
  variant = "primary",
  size = "md",
  className = "",
  ...props
}) {
  const baseStyles =
    "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-50";

  const variants = {
    primary: "bg-accent text-accent-foreground shadow-soft hover:bg-accent-hover",
    secondary:
      "border border-border-strong bg-bg-elevated text-text-primary shadow-soft hover:bg-bg-secondary",
    ghost: "text-text-secondary hover:bg-bg-secondary hover:text-text-primary",
    danger: "bg-status-danger text-white shadow-soft hover:opacity-90",
  };

  const sizes = {
    sm: "h-8 px-3 text-xs",
    md: "h-9 px-4 text-sm",
    lg: "h-11 px-5 text-sm",
    icon: "h-9 w-9 p-0",
  };

  return (
    <button
      type={type}
      className={`${baseStyles} ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
