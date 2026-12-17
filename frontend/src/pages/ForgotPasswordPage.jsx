import { AuthCardLayout } from "../features/auth/components/AuthCardLayout";
import { ForgotPasswordForm } from "../features/auth/components/ForgotPasswordForm";

export function ForgotPasswordPage() {
  return (
    <AuthCardLayout
      title="Forgot your password?"
      subtitle="Enter your email and we will send you a reset link"
    >
      <ForgotPasswordForm />
    </AuthCardLayout>
  );
}
