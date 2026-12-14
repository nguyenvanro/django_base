import os
import subprocess
import sys
from unittest.mock import patch

from django.conf import settings
from django.db import OperationalError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse


class HealthTests(SimpleTestCase):
    def test_liveness_needs_no_database(self):
        response = self.client.get(reverse("health"), secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertIn("no-store", response["Cache-Control"])

    def test_probe_rejects_writes(self):
        response = self.client.post(reverse("health"), secure=True)
        self.assertEqual(response.status_code, 405)

    @patch("apps.common.health.connection")
    def test_unavailable_database_returns_redacted_error(self, connection):
        connection.cursor.side_effect = OperationalError("sensitive")
        response = self.client.get(reverse("ready"), secure=True)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})


class ReadinessTests(TestCase):
    def test_ready_with_database(self):
        response = self.client.get(reverse("ready"), secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class DeploymentSettingsTests(SimpleTestCase):
    def test_bad_settings_fail_before_startup(self):
        for stage in ("uat", "production"):
            params = {
                "DJANGO_SETTINGS_MODULE": f"config.settings.{stage}",
                "DJANGO_SECRET_KEY": "test-only-" * 7,
                "ALLOWED_HOSTS": "example.com",
                "DB_HOST": "localhost",
                "DB_NAME": "ci",
                "DB_USER": "ci",
                "DB_PASSWORD": "ci",
            }
            for key, bad_value in (
                ("DJANGO_SECRET_KEY", ""),
                ("DJANGO_SECRET_KEY", "short"),
                ("ALLOWED_HOSTS", "*"),
                ("DB_PASSWORD", ""),
                ("DB_ENGINE", "django.db.backends.sqlite3"),
            ):
                with self.subTest(stage=stage, key=key, bad_value=bad_value):
                    result = subprocess.run(
                        [sys.executable, "manage.py", "check"],
                        env={**os.environ, **params, key: bad_value},
                        cwd=settings.BASE_DIR,
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("ImproperlyConfigured", result.stderr)
                    self.assertIn(key, result.stderr)
