import { AuthCardLayout } from "../features/auth/components/AuthCardLayout";
import { ResetPasswordForm } from "../features/auth/components/ResetPasswordForm";

export function ResetPasswordPage() {
  return (
    <AuthCardLayout
      title="Set a new password"
      subtitle="Choose a strong password for your Lumo account"
    >
      <ResetPasswordForm />
    </AuthCardLayout>
  );
}
