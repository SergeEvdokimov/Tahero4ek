__all__ = ["ProductionSettingsTests", "SettingsHelperUnitTests"]

import os
from pathlib import Path
import subprocess
import sys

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

LOAD_SETTINGS_SCRIPT = r"""
import os
import sys

sys.path.insert(0, {cwd!r})
os.chdir({cwd!r})

import coverage

cov = coverage.Coverage(data_suffix=True)
cov.start()
exit_code = 0
try:
    from django.core.exceptions import ImproperlyConfigured

    try:
        import notes.settings as settings_mod
    except ImproperlyConfigured as exc:
        print("IMPROPER:" + str(exc))
        exit_code = 1
    else:
        print("DEBUG:" + str(settings_mod.DEBUG))
        print("CACHE:" + settings_mod.CACHES["default"]["BACKEND"])
        print("HSTS:" + str(getattr(settings_mod, "SECURE_HSTS_SECONDS", 0)))
        print(
            "SSL_REDIRECT:"
            + str(getattr(settings_mod, "SECURE_SSL_REDIRECT", False))
        )
        print("SITE_URL:" + str(getattr(settings_mod, "SITE_URL", "")))
        print(
            "GIGACHAT_VERIFY:"
            + str(getattr(settings_mod, "GIGACHAT_VERIFY_SSL", None))
        )
        print(
            "SESSION_AGE:"
            + str(getattr(settings_mod, "SESSION_COOKIE_AGE", None))
        )
        csp = getattr(settings_mod, "CONTENT_SECURITY_POLICY", "")
        print("CSP:" + ("1" if "default-src 'self'" in csp else "0"))
finally:
    cov.stop()
    cov.save()

raise SystemExit(exit_code)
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

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertIn("DEBUG:False", result.stdout)
        self.assertIn("DatabaseCache", result.stdout)
        self.assertIn("HSTS:31536000", result.stdout)
        self.assertIn("SSL_REDIRECT:True", result.stdout)
        self.assertIn("SITE_URL:https://tahero4ek.ru", result.stdout)
        self.assertIn("CSP:1", result.stdout)
        self.assertIn("GIGACHAT_VERIFY:True", result.stdout)
        self.assertIn("SESSION_AGE:900", result.stdout)

    def test_enforce_no_debug_rejects_debug_true(self):
        result = _load_settings(
            {
                "DJANGO_DEBUG": "True",
                "DJANGO_ENFORCE_NO_DEBUG": "True",
                "DJANGO_TESTING": "",
            },
        )
        self.assertNotEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertIn("IMPROPER:", result.stdout)
        self.assertIn("DJANGO_ENFORCE_NO_DEBUG", result.stdout)

    def test_gigachat_verify_ssl_forced_true_in_production(self):
        result = _load_settings({"GIGACHAT_VERIFY_SSL": "false"})

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertIn("GIGACHAT_VERIFY:True", result.stdout)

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

    def test_missing_database_name_fails(self):
        result = _load_settings({"POSTGRE_NAME": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("POSTGRE_NAME", result.stdout + result.stderr)

    def test_missing_database_user_fails(self):
        result = _load_settings({"POSTGRE_USER": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("POSTGRE_USER", result.stdout + result.stderr)

    def test_missing_database_host_fails(self):
        result = _load_settings({"POSTGRE_HOST": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("POSTGRE_HOST", result.stdout + result.stderr)

    def test_missing_database_port_fails(self):
        result = _load_settings({"POSTGRE_PORT": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("POSTGRE_PORT", result.stdout + result.stderr)

    def test_insecure_dev_secret_key_fails_in_production(self):
        from notes.settings import DEV_INSECURE_SECRET_KEY

        result = _load_settings({"DJANGO_SECRET_KEY": DEV_INSECURE_SECRET_KEY})

        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "not allowed for production",
            result.stdout + result.stderr,
        )

    def test_csgo_secret_key_fails_in_production(self):
        result = _load_settings({"DJANGO_SECRET_KEY": "csgo"})

        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "not allowed for production",
            result.stdout + result.stderr,
        )

    def test_empty_allowed_hosts_fails(self):
        result = _load_settings({"DJANGO_ALLOWED_HOSTS": "  ,  "})

        self.assertEqual(result.returncode, 1)
        self.assertIn("ALLOWED_HOSTS", result.stdout + result.stderr)

    def test_missing_allowed_hosts_fails(self):
        result = _load_settings({"DJANGO_ALLOWED_HOSTS": None})

        self.assertEqual(result.returncode, 1)
        self.assertIn("DJANGO_ALLOWED_HOSTS", result.stdout + result.stderr)


class SettingsHelperUnitTests(django.test.SimpleTestCase):
    """Exercise importable helpers in-process."""

    def test_require_env_missing_raises(self):
        from django.core.exceptions import ImproperlyConfigured

        import notes.settings as settings_mod

        with unittest_env_cleared("MISSING_PROD_VAR"):
            with self.assertRaises(ImproperlyConfigured) as ctx:

                settings_mod.require_env("MISSING_PROD_VAR")

        self.assertIn("MISSING_PROD_VAR", str(ctx.exception))

    def test_require_env_returns_value(self):
        import notes.settings as settings_mod

        with unittest_env_set("NOTES_TEST_REQUIRE_ENV", " value "):
            self.assertEqual(
                settings_mod.require_env("NOTES_TEST_REQUIRE_ENV"),
                "value",
            )

    def test_validate_production_secret_key(self):
        from django.core.exceptions import ImproperlyConfigured

        import notes.settings as settings_mod

        with self.assertRaises(ImproperlyConfigured):
            settings_mod.validate_production_secret_key(
                settings_mod.DEV_INSECURE_SECRET_KEY,
            )

        with self.assertRaises(ImproperlyConfigured):

            settings_mod.validate_production_secret_key("csgo")

        with self.assertRaises(ImproperlyConfigured):

            settings_mod.validate_production_secret_key("short")

        settings_mod.validate_production_secret_key("x" * 50)

    def test_validate_production_allowed_hosts(self):
        from django.core.exceptions import ImproperlyConfigured

        import notes.settings as settings_mod

        with self.assertRaises(ImproperlyConfigured):

            settings_mod.validate_production_allowed_hosts("")

        with self.assertRaises(ImproperlyConfigured):

            settings_mod.validate_production_allowed_hosts("*")

        self.assertEqual(
            settings_mod.validate_production_allowed_hosts(
                "a.example,b.example",
            ),
            ["a.example", "b.example"],
        )

    def test_get_from_env_and_parse_hosts(self):
        import notes.settings as settings_mod

        with unittest_env_set("NOTES_TEST_BOOL", "YES"):
            self.assertTrue(
                settings_mod.get_from_env("NOTES_TEST_BOOL", "false"),
            )

        with unittest_env_set("NOTES_TEST_BOOL", "0"):
            self.assertFalse(
                settings_mod.get_from_env("NOTES_TEST_BOOL", "true"),
            )

        with unittest_env_cleared("NOTES_TEST_BOOL"):
            self.assertFalse(
                settings_mod.get_from_env("NOTES_TEST_BOOL", "false"),
            )

        self.assertEqual(
            settings_mod.parse_allowed_hosts(" a.com , ,b.com "),
            ["a.com", "b.com"],
        )


class _EnvCtx:
    def __init__(self, key, value=None, *, clear=False):
        self.key = key
        self.value = value
        self.clear = clear
        self._had = False
        self._old = None

    def __enter__(self):
        import os

        self._had = self.key in os.environ
        self._old = os.environ.get(self.key)
        if self.clear:
            os.environ.pop(self.key, None)
        else:

            os.environ[self.key] = self.value

        return self

    def __exit__(self, *exc):
        import os

        if self._had:
            os.environ[self.key] = self._old
        else:
            os.environ.pop(self.key, None)


def unittest_env_set(key, value):
    return _EnvCtx(key, value)


def unittest_env_cleared(key):
    return _EnvCtx(key, clear=True)
