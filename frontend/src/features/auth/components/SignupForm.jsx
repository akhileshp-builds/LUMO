import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle } from "lucide-react";
import { Button } from "../../../components/ui/Button";
import { Input } from "../../../components/ui/Input";
import { PasswordInput } from "../../../components/ui/PasswordInput";
import { Spinner } from "../../../components/ui/Spinner";
import { signupSchema, zodResolver } from "../../../utils/validators";
import { useAuth } from "../hooks/useAuth";

export function SignupForm() {
  const { register: registerAccount } = useAuth();
  const navigate = useNavigate();
  const [apiError, setApiError] = useState("");

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(signupSchema),
    defaultValues: {
      full_name: "",
      email: "",
      password: "",
      confirm_password: "",
    },
  });

  const onSubmit = async (values) => {
    setApiError("");
    try {
      await registerAccount(values);
      navigate("/", { replace: true });
    } catch (error) {
      if (error.details && typeof error.details === "object") {
        let mappedFieldError = false;
        Object.entries(error.details).forEach(([field, messages]) => {
          if (
            ["full_name", "email", "password", "confirm_password"].includes(field) &&
            Array.isArray(messages) &&
            messages.length > 0
          ) {
            setError(field, { type: "server", message: messages[0] });
            mappedFieldError = true;
          }
        });
        if (mappedFieldError) return;
      }
      setApiError(error.message || "Unable to create account. Please try again.");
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

      <Input
        id="signup-full-name"
        type="text"
        label="Full name"
        placeholder="Alex Rivera"
        autoComplete="name"
        error={errors.full_name?.message}
        {...register("full_name")}
      />

      <Input
        id="signup-email"
        type="email"
        label="Email"
        placeholder="you@example.com"
        autoComplete="email"
        error={errors.email?.message}
        {...register("email")}
      />

      <PasswordInput
        id="signup-password"
        label="Password"
        placeholder="At least 8 characters with letters & numbers"
        autoComplete="new-password"
        error={errors.password?.message}
        {...register("password")}
      />

      <PasswordInput
        id="signup-confirm-password"
        label="Confirm password"
        placeholder="Re-enter your password"
        autoComplete="new-password"
        error={errors.confirm_password?.message}
        {...register("confirm_password")}
      />

      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? (
          <>
            <Spinner size={16} className="text-accent-foreground" />
            <span>Creating account...</span>
          </>
        ) : (
          "Create account"
        )}
      </Button>

      <p className="text-center text-sm text-text-secondary">
        Already have an account?{" "}
        <Link to="/login" className="font-medium text-accent hover:text-accent-hover">
          Sign in
        </Link>
      </p>
    </form>
  );
}
