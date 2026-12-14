"""Local only. Shell variables take precedence over the optional .env file."""

import os

from dotenv import load_dotenv

from .env import BASE_DIR, SQLITE, csv, postgres

load_dotenv(BASE_DIR / ".env")

from .base import *  # noqa: E402,F403

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or "django-insecure-only-for-local-development"
DEBUG = True
ALLOWED_HOSTS = csv("ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]")
ENABLE_API_DOCS = True

if os.getenv("DB_ENGINE", SQLITE) == SQLITE:
    DATABASES = {
        "default": {"ENGINE": SQLITE, "NAME": os.getenv("DB_NAME") or BASE_DIR / "db.sqlite3"}
    }
else:
    DATABASES = {"default": postgres()}
