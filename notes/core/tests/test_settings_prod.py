__all__ = ["ProductionSettingsTests"]

import os
import subprocess
import sys
from pathlib import Path

import django.test

MANAGE_DIR = Path(__file__).resolve().parents[2]
PYTHON = sys.executable

VALID_PROD_ENV = {
    "DJANGO_DEBUG": "False",
    "DJANGO_SECRET_KEY": "x" * 50,
    "DJANGO_ALLOWED_HOSTS": "tahero4ek.ru,www.tahero4ek.ru",
    "POSTGRE_NAME": "notes",
    "POSTGRE_USER": "django",
    "POSTGRE_PASSWORD": "secure-database-password",
    "POSTGRE_HOST": "127.0.0.1",
    "POSTGRE_PORT": "5432",
}

LOAD_SETTINGS_SCRIPT = """
import os
import sys

sys.path.insert(0, {cwd!r})
os.chdir({cwd!r})

from django.core.exceptions import ImproperlyConfigured

try:
    import notes.settings  # noqa: F401
except ImproperlyConfigured as exc:
    print("IMPROPER:" + str(exc))
    raise SystemExit(1)

raise SystemExit(0)
"""


def _load_settings(env_overrides):
    env = os.environ.copy()
    env.update(VALID_PROD_ENV)
    env.update(env_overrides)
    for key, value in list(env.items()):
        if value is None:
            # Empty string blocks load_dotenv() from filling the var from .env.
            env[key] = ""

    return subprocess.run(
        [PYTHON, "-c", LOAD_SETTINGS_SCRIPT.format(cwd=str(MANAGE_DIR))],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class ProductionSettingsTests(django.test.SimpleTestCase):
    def test_valid_production_env_loads_settings(self):
        result = _load_settings({})

        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)

    def test_missing_secret_key_fails(self):
        result = _load_settings({"DJANGO_SECRET_KEY": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("DJANGO_SECRET_KEY", result.stdout + result.stderr)

    def test_short_secret_key_fails(self):
        result = _load_settings({"DJANGO_SECRET_KEY": "short"})

        self.assertEqual(result.returncode, 1)
        self.assertIn("50 characters", result.stdout + result.stderr)

    def test_wildcard_allowed_hosts_fails(self):
        result = _load_settings({"DJANGO_ALLOWED_HOSTS": "*"})

        self.assertEqual(result.returncode, 1)
        self.assertIn("ALLOWED_HOSTS", result.stdout + result.stderr)

    def test_missing_database_password_fails(self):
        result = _load_settings({"POSTGRE_PASSWORD": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("POSTGRE_PASSWORD", result.stdout + result.stderr)

    def test_insecure_dev_secret_key_fails_in_production(self):
        from notes.settings import DEV_INSECURE_SECRET_KEY

        result = _load_settings({"DJANGO_SECRET_KEY": DEV_INSECURE_SECRET_KEY})

        self.assertEqual(result.returncode, 1)
        self.assertIn("not allowed for production", result.stdout + result.stderr)
