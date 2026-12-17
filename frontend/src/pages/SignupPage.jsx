import { AuthCardLayout } from "../features/auth/components/AuthCardLayout";
import { SignupForm } from "../features/auth/components/SignupForm";

export function SignupPage() {
  return (
    <AuthCardLayout title="Create your account" subtitle="Get started with Lumo AI Chat Platform">
      <SignupForm />
    </AuthCardLayout>
  );
}
