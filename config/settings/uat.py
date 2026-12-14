import os

from .deployed import *  # noqa: F403

ENABLE_API_DOCS = True
SECURE_HSTS_SECONDS = int(os.getenv("HSTS_SECONDS", "300"))
