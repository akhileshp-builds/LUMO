import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { AlertCircle, CheckCircle2 } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { PasswordInput } from "../../../components/ui/PasswordInput";
import { Spinner } from "../../../components/ui/Spinner";
import { resetPasswordSchema, zodResolver } from "../../../utils/validators";
import { authService } from "../services/authService";

export function ResetPasswordForm() {
  const [searchParams] = useSearchParams();
  const uid = searchParams.get("uid") || "";
  const token = searchParams.get("token") || "";

  const [apiError, setApiError] = useState("");
  const [isResetComplete, setIsResetComplete] = useState(false);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: {
      new_password: "",
      confirm_password: "",
    },
  });

  if (!uid || !token) {
    return (
      <div className="space-y-4">
        <div
          role="alert"
          className="flex items-start gap-2 rounded-lg border border-status-danger/30 bg-status-danger/10 p-3 text-sm text-status-danger"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>This password reset link is missing required parameters or is invalid.</span>
        </div>
        <Link
          to="/forgot-password"
          className="block text-center text-sm font-medium text-accent hover:text-accent-hover"
        >
          Request a new reset link
        </Link>
      </div>
    );
  }

  if (isResetComplete) {
    return (
      <div className="space-y-4">
        <div
          role="status"
          className="flex items-start gap-2 rounded-lg border border-status-success/30 bg-status-success/10 p-3 text-sm text-status-success"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>Your password has been reset successfully. You can now sign in.</span>
        </div>
        <Link
          to="/login"
          className="inline-flex w-full items-center justify-center rounded-lg bg-accent px-4 py-2 text-sm font-medium text-accent-foreground hover:bg-accent-hover"
        >
          Go to sign in
        </Link>
      </div>
    );
  }

  const onSubmit = async (values) => {
    setApiError("");
    try {
      await authService.confirmPasswordReset({
        uid,
        token,
        new_password: values.new_password,
        confirm_password: values.confirm_password,
      });
      setIsResetComplete(true);
    } catch (error) {
      if (error.details && typeof error.details === "object") {
        let mapped = false;
        Object.entries(error.details).forEach(([field, messages]) => {
          if (
            ["new_password", "confirm_password"].includes(field) &&
            Array.isArray(messages) &&
            messages.length > 0
          ) {
            setError(field, { type: "server", message: messages[0] });
            mapped = true;
          }
        });
        if (mapped) return;
      }
      setApiError(error.message || "Unable to reset password. Please request a new link.");
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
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
        id="reset-new-password"
        label="New password"
        placeholder="At least 8 characters with letters & numbers"
        autoComplete="new-password"
        error={errors.new_password?.message}
        {...register("new_password")}
      />

      <PasswordInput
        id="reset-confirm-password"
        label="Confirm new password"
        placeholder="Re-enter your new password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...register("confirm_password")}
      />

      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? (
          <>
            <Spinner size={16} className="text-accent-foreground" />
            <span>Updating password...</span>
          </>
        ) : (
          "Reset password"
        )}
      </Button>
    </form>
  );
}
