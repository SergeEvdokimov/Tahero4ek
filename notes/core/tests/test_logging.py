__all__ = ["LoggingSettingsTests"]

from pathlib import Path

import django.conf
import django.test


class LoggingSettingsTests(django.test.SimpleTestCase):
    def test_logging_uses_rotating_file_handlers(self):
        logging_config = django.conf.settings.LOGGING
        logs_dir = Path(django.conf.settings.BASE_DIR) / "logs"

        self.assertFalse(logging_config["disable_existing_loggers"])

        formatters = logging_config["formatters"]
        self.assertIn("verbose", formatters)
        self.assertEqual(
            formatters["verbose"]["format"],
            "{asctime} {levelname} [{name}] {message}",
        )
        self.assertEqual(formatters["verbose"]["style"], "{")

        handlers = logging_config["handlers"]
        self.assertEqual(handlers["console"]["class"], "logging.StreamHandler")
        self.assertEqual(
            handlers["app_file"]["class"],
            "logging.handlers.RotatingFileHandler",
        )
        self.assertEqual(
            handlers["error_file"]["class"],
            "logging.handlers.RotatingFileHandler",
        )
        self.assertEqual(
            Path(handlers["app_file"]["filename"]),
            logs_dir / "django.log",
        )
        self.assertEqual(
            Path(handlers["error_file"]["filename"]),
            logs_dir / "django_error.log",
        )
        self.assertEqual(handlers["app_file"]["level"], "INFO")
        self.assertEqual(handlers["error_file"]["level"], "ERROR")
        self.assertEqual(handlers["app_file"]["maxBytes"], 5_000_000)
        self.assertEqual(handlers["error_file"]["maxBytes"], 2_000_000)
        self.assertEqual(handlers["app_file"]["backupCount"], 5)
        self.assertEqual(handlers["error_file"]["backupCount"], 3)

        loggers = logging_config["loggers"]
        for name in ("api", "chess", "core", "experience"):
            self.assertEqual(loggers[name]["level"], "INFO")
            self.assertFalse(loggers[name]["propagate"])

            self.assertIn("app_file", loggers[name]["handlers"])

        self.assertEqual(loggers["download"]["level"], "WARNING")
        self.assertEqual(loggers["django.request"]["level"], "WARNING")
        self.assertEqual(loggers["django.security"]["level"], "WARNING")
        self.assertEqual(loggers["axes"]["level"], "WARNING")

        root = logging_config["root"]
        self.assertEqual(root["level"], "ERROR")
        self.assertIn("error_file", root["handlers"])

        # DEBUG vs prod are baked at settings import
        # (test runner may flip DEBUG).
        self.assertIn(handlers["console"]["level"], {"DEBUG", "INFO"})
        self.assertIn(loggers["django"]["level"], {"INFO", "WARNING"})
        if handlers["console"]["level"] == "DEBUG":
            self.assertEqual(loggers["django"]["level"], "INFO")
        else:
            self.assertEqual(loggers["django"]["level"], "WARNING")
