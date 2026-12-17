import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { AlertCircle, Calendar, Mail, ShieldCheck } from "lucide-react";
import { Avatar } from "../../../components/ui/Avatar";
import { Badge } from "../../../components/ui/Badge";
import { Button } from "../../../components/ui/Button";
import { Card } from "../../../components/ui/Card";
import { Input } from "../../../components/ui/Input";
import { Spinner } from "../../../components/ui/Spinner";
import { useToast } from "../../../context/ToastContext";
import { formatDateTime } from "../../../utils/formatDate";
import { profileSchema, zodResolver } from "../../../utils/validators";
import { useAuth } from "../../auth/hooks/useAuth";
import { profileService } from "../services/profileService";

export function ProfileForm({ profile }) {
  const { updateUser } = useAuth();
  const { addToast } = useToast();
  const [apiError, setApiError] = useState("");

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting, isDirty },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: profile?.full_name || "",
    },
  });

  useEffect(() => {
    reset({ full_name: profile?.full_name || "" });
  }, [profile?.full_name, reset]);

  const onSubmit = async (values) => {
    setApiError("");
    try {
      const updatedUser = await profileService.updateProfile(values);
      updateUser(updatedUser);
      reset({ full_name: updatedUser.full_name });
      addToast({ title: "Profile updated", variant: "success" });
    } catch (error) {
      setApiError(error.message || "Unable to update profile.");
    }
  };

  return (
    <Card className="space-y-6">
      <div className="flex flex-wrap items-center gap-4">
        <Avatar name={profile?.full_name || profile?.email} size="lg" />
        <div className="min-w-0 flex-1">
          <h2 className="truncate text-lg font-semibold text-text-primary">
            {profile?.full_name || "Lumo User"}
          </h2>
          <p className="truncate text-sm text-text-secondary">{profile?.email}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="success">{profile?.account_status || "active"}</Badge>
          <Badge variant="neutral">{profile?.role || "user"}</Badge>
        </div>
      </div>

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4 border-t border-border-subtle pt-5"
      >
        {apiError ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-status-danger/30 bg-status-danger/10 p-3 text-sm text-status-danger"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{apiError}</span>
          </div>
        ) : null}

        <Input
          id="profile-full-name"
          label="Full name"
          placeholder="Your display name"
          error={errors.full_name?.message}
          {...register("full_name")}
        />

        <div className="grid gap-4 text-sm sm:grid-cols-2">
          <div className="rounded-xl border border-border-subtle bg-bg-primary p-3">
            <div className="flex items-center gap-1.5 text-xs text-text-muted">
              <Mail className="h-3.5 w-3.5" />
              <span>Email address</span>
            </div>
            <p className="mt-1 font-medium text-text-primary">{profile?.email}</p>
          </div>

          <div className="rounded-xl border border-border-subtle bg-bg-primary p-3">
            <div className="flex items-center gap-1.5 text-xs text-text-muted">
              <Calendar className="h-3.5 w-3.5" />
              <span>Account created</span>
            </div>
            <p className="mt-1 font-medium text-text-primary">
              {profile?.created_at ? formatDateTime(profile.created_at) : "Active"}
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between pt-1">
          <span className="flex items-center gap-1.5 text-xs text-text-muted">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Email and role changes are managed by administrators.</span>
          </span>

          <Button type="submit" disabled={isSubmitting || !isDirty}>
            {isSubmitting ? (
              <>
                <Spinner size={15} className="text-accent-foreground" />
                <span>Saving...</span>
              </>
            ) : (
              "Save profile"
            )}
          </Button>
        </div>
      </form>
    </Card>
  );
}
