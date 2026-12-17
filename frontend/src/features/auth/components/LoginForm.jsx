import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Input } from "../../../components/ui/Input";
import { PasswordInput } from "../../../components/ui/PasswordInput";
import { Spinner } from "../../../components/ui/Spinner";
import { loginSchema, zodResolver } from "../../../utils/validators";
import { useAuth } from "../hooks/useAuth";

export function LoginForm() {
  const { login, sessionExpired, clearSessionExpired } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [apiError, setApiError] = useState("");

  const redirectTo = location.state?.from?.pathname || "/";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
    },
  });

  const onSubmit = async (values) => {
    setApiError("");
    clearSessionExpired();
    try {
      await login(values);
      navigate(redirectTo, { replace: true });
    } catch (error) {
      setApiError(error.message || "Unable to sign in. Please try again.");
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      {sessionExpired ? (
        <div
          role="status"
          className="flex items-start gap-2 rounded-lg border border-status-warning/30 bg-status-warning/10 p-3 text-sm text-status-warning"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>Your session expired. Please sign in again.</span>
        </div>
      ) : null}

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
        id="login-email"
        type="email"
        label="Email"
        placeholder="you@example.com"
        autoComplete="email"
        error={errors.email?.message}
        {...register("email")}
      />

      <div className="space-y-1.5">
        <PasswordInput
          id="login-password"
          label="Password"
          placeholder="Enter your password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register("password")}
        />
        <div className="flex justify-end">
          <Link
            to="/forgot-password"
            className="text-xs font-medium text-accent hover:text-accent-hover"
          >
            Forgot password?
          </Link>
        </div>
      </div>

      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? (
          <>
            <Spinner size={16} className="text-accent-foreground" />
            <span>Signing in...</span>
          </>
        ) : (
          "Sign in"
        )}
      </Button>

      <p className="text-center text-sm text-text-secondary">
        Don&apos;t have an account?{" "}
        <Link to="/signup" className="font-medium text-accent hover:text-accent-hover">
          Create one
        </Link>
      </p>
    </form>
  );
}
