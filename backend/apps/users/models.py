"""Custom user model for the Lumo AI Chat Platform."""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from apps.common.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from apps.users.managers import CustomUserManager


class CustomUser(UUIDPrimaryKeyMixin, TimestampMixin, AbstractBaseUser, PermissionsMixin):
    """Primary user identity model using email authentication and account status tracking."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Admin"
        SUPER_ADMIN = "super_admin", "Super Admin"

    class AccountStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        PENDING_VERIFICATION = "pending_verification", "Pending Verification"
        DEACTIVATED = "deactivated", "Deactivated"

    email = models.EmailField(max_length=255, unique=True)
    full_name = models.CharField(max_length=150, blank=True, default="")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    account_status = models.CharField(
        max_length=30,
        choices=AccountStatus.choices,
        default=AccountStatus.ACTIVE,
    )
    token_version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["account_status", "role"], name="users_status_role_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="users_email_ci_unique",
            ),
            models.CheckConstraint(
                condition=Q(role__in=["user", "admin", "super_admin"]),
                name="users_valid_role_check",
            ),
            models.CheckConstraint(
                condition=Q(
                    account_status__in=[
                        "active",
                        "suspended",
                        "pending_verification",
                        "deactivated",
                    ]
                ),
                name="users_valid_account_status_check",
            ),
            models.CheckConstraint(
                condition=Q(token_version__gte=1),
                name="users_token_version_gte_1",
            ),
        ]

    def clean(self):
        """Normalize email before model validation."""
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()

    def save(self, *args, **kwargs):
        """Ensure normalized email and synchronized is_active flag on save."""
        if self.email:
            self.email = self.email.strip().lower()
        self.is_active = self.account_status == self.AccountStatus.ACTIVE
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.email


class UserSettings(UUIDPrimaryKeyMixin, TimestampMixin):
    """Per-user default generation and appearance preferences (1:1 with CustomUser)."""

    class Theme(models.TextChoices):
        SYSTEM = "system", "System"
        LIGHT = "light", "Light"
        DARK = "dark", "Dark"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="settings",
    )
    preferred_model = models.CharField(
        max_length=100,
        default="claude-sonnet-4-20250514",
    )
    temperature = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.70"),
    )
    max_tokens = models.PositiveIntegerField(default=4096)
    system_prompt = models.TextField(blank=True, default="")
    theme = models.CharField(max_length=15, choices=Theme.choices, default=Theme.SYSTEM)
    stream_responses = models.BooleanField(default=True)

    class Meta:
        db_table = "user_settings"
        constraints = [
            models.CheckConstraint(
                condition=Q(temperature__gte=Decimal("0.00")) & Q(temperature__lte=Decimal("1.00")),
                name="user_settings_temperature_range",
            ),
            models.CheckConstraint(
                condition=Q(max_tokens__gte=1) & Q(max_tokens__lte=32768),
                name="user_settings_max_tokens_range",
            ),
            models.CheckConstraint(
                condition=Q(theme__in=["system", "light", "dark"]),
                name="user_settings_valid_theme",
            ),
        ]

    def __str__(self) -> str:
        return f"Settings({self.user.email})"
