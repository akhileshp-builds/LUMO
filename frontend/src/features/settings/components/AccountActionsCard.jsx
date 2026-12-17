import { LogOut, ShieldCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Badge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { Card } from "../../../components/ui/Card";
import { formatDateTime } from "../../../utils/formatDate";
import { useAuth } from "../../auth/hooks/useAuth";

export function AccountActionsCard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-accent" />
          <h2 className="text-base font-semibold text-text-primary">Account Information</h2>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="success">{user?.account_status || "active"}</Badge>
          <Badge variant="neutral">{user?.role || "user"}</Badge>
        </div>
      </div>

      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-xs text-text-muted">Signed in as</dt>
          <dd className="mt-0.5 font-medium text-text-primary">{user?.email}</dd>
        </div>
        <div>
          <dt className="text-xs text-text-muted">Member since</dt>
          <dd className="mt-0.5 font-medium text-text-primary">
            {user?.created_at ? formatDateTime(user.created_at) : "Active"}
          </dd>
        </div>
      </dl>

      <div className="flex items-center justify-between border-t border-border-subtle pt-4">
        <p className="text-xs text-text-secondary">
          Sign out of your current session on this device.
        </p>
        <Button variant="secondary" onClick={handleLogout}>
          <LogOut className="h-4 w-4" />
          <span>Sign out</span>
        </Button>
      </div>
    </Card>
  );
}
