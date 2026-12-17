import { Link } from "react-router-dom";
import { Card } from "../components/ui/Card";

export function NotFoundPage() {
  return (
    <Card className="mx-auto max-w-md text-center">
      <h1 className="text-xl font-semibold text-text-primary">Page not found</h1>
      <p className="mt-2 text-sm text-text-secondary">
        The requested route does not exist in the Phase 2 foundation.
      </p>
      <Link
        to="/"
        className="mt-4 inline-block rounded-lg bg-accent px-4 py-2 text-sm font-medium text-accent-foreground hover:bg-accent-hover"
      >
        Back to Home
      </Link>
    </Card>
  );
}
