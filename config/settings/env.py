"""Settings helpers. Values are supplied by the process, not committed to Git."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parents[2]
POSTGRES = "django.db.backends.postgresql"
SQLITE = "django.db.backends.sqlite3"


def required(name):
    value = os.getenv(name)
    if not value or not value.strip():
        raise ImproperlyConfigured(f"Missing environment variable: {name}")
    return value


def csv(name, default=""):
    return [s.strip() for s in os.getenv(name, default).split(",") if s.strip()]


def postgres():
    if os.getenv("DB_ENGINE", POSTGRES) != POSTGRES:
        raise ImproperlyConfigured("Set DB_ENGINE=django.db.backends.postgresql")
    return {
        "ENGINE": POSTGRES,
        "NAME": required("DB_NAME"),
        "USER": required("DB_USER"),
        "PASSWORD": required("DB_PASSWORD"),
        "HOST": required("DB_HOST"),
        "PORT": os.getenv("DB_PORT", "5432"),
        "OPTIONS": {
            "connect_timeout": 5,
            "sslmode": os.getenv("DB_SSLMODE", "require"),
        },
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
