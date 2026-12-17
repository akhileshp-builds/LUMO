import { AuthCardLayout } from "../features/auth/components/AuthCardLayout";
import { LoginForm } from "../features/auth/components/LoginForm";

export function LoginPage() {
  return (
    <AuthCardLayout title="Welcome back" subtitle="Sign in to continue to Lumo">
      <LoginForm />
    </AuthCardLayout>
  );
}
