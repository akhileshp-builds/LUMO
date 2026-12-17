export function Card({ children, className = "" }) {
  return (
    <div
      className={`rounded-xl border border-border-subtle bg-bg-elevated p-6 shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}
