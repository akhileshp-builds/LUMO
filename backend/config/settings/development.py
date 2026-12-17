"""Development settings for Lumo backend."""

import os

from .base import *  # noqa: F403

DEBUG = True
AUTH_COOKIE_SECURE = False

if not SECRET_KEY:  # noqa: F405
    SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-insecure-fallback-key-change-me")

REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = [  # noqa: F405
    "rest_framework.renderers.JSONRenderer",
    "rest_framework.renderers.BrowsableAPIRenderer",
]
