"""Custom user manager for email-based user creation."""

from django.contrib.auth.base_user import BaseUserManager


class CustomUserManager(BaseUserManager):
    """Manager for CustomUser using normalized email as the unique identifier."""

    use_in_migrations = True

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        """Create and save a regular CustomUser with normalized email."""
        if not email:
            raise ValueError("The email address must be provided.")

        normalized_email = self.normalize_email(email).strip().lower()
        extra_fields.setdefault("role", "user")
        extra_fields.setdefault("account_status", "active")
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields["is_active"] = extra_fields["account_status"] == "active"

        user = self.model(email=normalized_email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        """Create and save a superuser with full administrative flags."""
        extra_fields.setdefault("role", "super_admin")
        extra_fields.setdefault("account_status", "active")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email=email, password=password, **extra_fields)
