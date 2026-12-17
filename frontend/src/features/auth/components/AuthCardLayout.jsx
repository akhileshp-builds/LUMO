import { MessageSquare } from "lucide-react";
import { Card } from "../../../components/ui/Card";

export function AuthCardLayout({ title, subtitle, children }) {
  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center py-6">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-accent text-accent-foreground shadow-sm">
            <MessageSquare className="h-5 w-5" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">{title}</h1>
          {subtitle ? <p className="mt-1.5 text-sm text-text-secondary">{subtitle}</p> : null}
        </div>
        <Card>{children}</Card>
      </div>
    </div>
  );
}
