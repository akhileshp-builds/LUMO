import { useState } from "react";
import { useForm } from "react-hook-form";
import { AlertCircle, KeyRound } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Card } from "../../../components/ui/Card";
import { PasswordInput } from "../../../components/ui/PasswordInput";
import { Spinner } from "../../../components/ui/Spinner";
import { useToast } from "../../../context/ToastContext";
import { changePasswordSchema, zodResolver } from "../../../utils/validators";
import { authService } from "../../auth/services/authService";

export function ChangePasswordForm() {
  const { addToast } = useToast();
  const [apiError, setApiError] = useState("");

  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: {
      current_password: "",
      new_password: "",
      confirm_password: "",
    },
  });

  const onSubmit = async (values) => {
    setApiError("");
    try {
      await authService.changePassword(values);
      reset();
      addToast({
        title: "Password changed",
        description: "Other active sessions have been signed out.",
        variant: "success",
      });
    } catch (error) {
      if (error.details && typeof error.details === "object") {
        let mapped = false;
        Object.entries(error.details).forEach(([field, messages]) => {
          if (
            ["current_password", "new_password", "confirm_password"].includes(field) &&
            Array.isArray(messages) &&
            messages.length > 0
          ) {
            setError(field, { type: "server", message: messages[0] });
            mapped = true;
          }
        });
        if (mapped) return;
      }
      setApiError(error.message || "Unable to change password.");
    }
  };

  return (
    <Card>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-accent" />
          <h2 className="text-base font-semibold text-text-primary">Change Password</h2>
        </div>

        {apiError ? (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-lg border border-status-danger/30 bg-status-danger/10 p-3 text-sm text-status-danger"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{apiError}</span>
          </div>
        ) : null}

        <PasswordInput
          id="settings-current-password"
          label="Current password"
          placeholder="Enter your current password"
          autoComplete="current-password"
          error={errors.current_password?.message}
          {...register("current_password")}
        />

        <PasswordInput
          id="settings-new-password"
          label="New password"
          placeholder="At least 8 characters with letters & numbers"
          autoComplete="new-password"
          error={errors.new_password?.message}
          {...register("new_password")}
        />

        <PasswordInput
          id="settings-confirm-password"
          label="Confirm new password"
          placeholder="Re-enter your new password"
          autoComplete="new-password"
          error={errors.confirm_password?.message}
          {...register("confirm_password")}
        />

        <div className="flex justify-end">
          <Button type="submit" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Spinner size={15} className="text-accent-foreground" />
                <span>Updating password...</span>
              </>
            ) : (
              "Update password"
            )}
          </Button>
        </div>
      </form>
    </Card>
  );
}
