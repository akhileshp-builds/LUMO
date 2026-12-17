import { useQuery } from "@tanstack/react-query";
import { Activity } from "lucide-react";
import { Card } from "../components/ui/Card";
import { Spinner } from "../components/ui/Spinner";
import { useAuth } from "../features/auth/hooks/useAuth";
import { ProfileForm } from "../features/profile/components/ProfileForm";
import { profileService } from "../features/profile/services/profileService";

export function ProfilePage() {
  const { user } = useAuth();

  const { data: serverProfile } = useQuery({
    queryKey: ["user-profile"],
    queryFn: profileService.getProfile,
    retry: false,
  });

  const { data: usage, isLoading: isLoadingUsage } = useQuery({
    queryKey: ["usage-summary", "30d"],
    queryFn: () => profileService.getUsageSummary({ period: "30d" }),
    retry: false,
  });

  const profile = serverProfile || user;

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Profile</h1>
        <p className="mt-1 text-sm text-text-secondary">
          Manage your profile details and inspect your recent AI usage.
        </p>
      </div>

      <ProfileForm profile={profile} />

      <Card className="space-y-4">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-accent" />
          <h2 className="text-base font-semibold text-text-primary">30-Day Usage Summary</h2>
        </div>

        {isLoadingUsage ? (
          <div className="flex items-center gap-2 text-sm text-text-secondary">
            <Spinner />
            <span>Loading usage summary...</span>
          </div>
        ) : (
          <dl className="grid gap-4 text-sm sm:grid-cols-4">
            <div>
              <dt className="text-xs text-text-muted">Requests</dt>
              <dd className="mt-1 text-lg font-semibold text-text-primary">
                {usage?.total_requests ?? 0}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-text-muted">Input Tokens</dt>
              <dd className="mt-1 text-lg font-semibold text-text-primary">
                {usage?.total_input_tokens ?? 0}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-text-muted">Output Tokens</dt>
              <dd className="mt-1 text-lg font-semibold text-text-primary">
                {usage?.total_output_tokens ?? 0}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-text-muted">Estimated Cost</dt>
              <dd className="mt-1 text-lg font-semibold text-text-primary">
                ${usage?.estimated_cost_usd ?? "0.000000"}
              </dd>
            </div>
          </dl>
        )}
      </Card>
    </div>
  );
}
