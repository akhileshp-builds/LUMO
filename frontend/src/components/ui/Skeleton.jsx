export function Skeleton({ className = "" }) {
  return (
    <div aria-hidden="true" className={`animate-pulse rounded-lg bg-bg-tertiary ${className}`} />
  );
}
