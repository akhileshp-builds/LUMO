"""Common infrastructure app configuration."""

from django.apps import AppConfig


class CommonConfig(AppConfig):
    """AppConfig for shared backend infrastructure."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"
