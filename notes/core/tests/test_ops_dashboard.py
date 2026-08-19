__all__ = ["OpsDashboardAccessTests", "OpsStatusHelpersTests"]

from pathlib import Path
from unittest import mock

from django.contrib.auth.models import User
from django.test import override_settings, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

import core.ops_status
import core.test_utils

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class OpsDashboardAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="ops_staff",
            password="pass12345",
            is_staff=True,
        )

    def test_guest_is_redirected(self):
        response = self.client.get(reverse("ops_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/account/login/", response["Location"])

    def test_staff_without_otp_is_redirected(self):
        self.client.login(username="ops_staff", password="pass12345")
        response = self.client.get(reverse("ops_dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_non_staff_is_redirected(self):
        User.objects.create_user(
            username="ops_user",
            password="pass12345",
            is_staff=False,
        )
        self.client.login(username="ops_user", password="pass12345")
        response = self.client.get(reverse("ops_dashboard"))
        self.assertEqual(response.status_code, 302)

    @mock.patch("core.ops_status.collect_ops_status")
    def test_verified_staff_sees_dashboard(self, collect_mock):
        check = core.ops_status.CheckResult(
            "api",
            "API process",
            True,
            "ok",
        )
        collect_mock.return_value = {
            "ok": True,
            "checked_at": timezone.now(),
            "checks": [check],
            "ok_count": 1,
            "total_count": 1,
            "fail_count": 0,
            "healthy_pct": 100,
            "failing": [],
            "incident": None,
            "environment": "local",
            "host": "test",
        }
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("ops_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ops")
        self.assertContains(response, "HEALTHY")
        self.assertContains(response, "OK")
        self.assertEqual(response["Cache-Control"], "private, no-store")

    @mock.patch("core.ops_status.collect_ops_status")
    def test_json_format(self, collect_mock):
        check = core.ops_status.CheckResult(
            "disk",
            "Disk",
            False,
            "full",
        )
        collect_mock.return_value = {
            "ok": False,
            "checked_at": timezone.now(),
            "checks": [check],
            "ok_count": 0,
            "total_count": 1,
            "fail_count": 1,
            "healthy_pct": 0,
            "failing": [check],
            "incident": core.ops_status.incident_for_check(check),
            "environment": "local",
            "host": "test",
        }
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(
            reverse("ops_dashboard"),
            {"format": "json"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["checks"][0]["key"], "disk")

    @mock.patch("core.ops_status.collect_ops_status")
    def test_degraded_shows_incident(self, collect_mock):
        check = core.ops_status.CheckResult(
            "celery",
            "Celery worker",
            False,
            "no ping replies",
        )
        collect_mock.return_value = {
            "ok": False,
            "checked_at": timezone.now(),
            "checks": [check],
            "ok_count": 0,
            "total_count": 1,
            "fail_count": 1,
            "healthy_pct": 0,
            "failing": [check],
            "incident": core.ops_status.incident_for_check(check),
            "environment": "local",
            "host": "test",
        }
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get(reverse("ops_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "DEGRADED")
        self.assertContains(response, "Incident: Celery worker failure")
        self.assertContains(response, "FAIL")
        self.assertContains(response, "is-bad")


class OpsStatusHelpersTests(SimpleTestCase):
    def test_safe_detail_redacts_url_password(self):
        raw = "Error connecting to redis://:s3cret@redis:6379/0 boom"
        cleaned = core.ops_status._safe_detail(raw)
        self.assertNotIn("s3cret", cleaned)
        self.assertIn(":***@", cleaned)

    def test_disk_ok_on_base_dir(self):
        result = core.ops_status._check_disk(path=str(Path.cwd()))
        self.assertEqual(result.key, "disk")
        self.assertIsInstance(result.ok, bool)
        self.assertIn("% used", result.detail)

    def test_backup_missing_is_fail(self):
        with override_settings(OPS_BACKUP_DIR="/nonexistent/ops-backups-xyz"):
            result = core.ops_status._check_backup()

        self.assertFalse(result.ok)
        self.assertIn("no scheduled_", result.detail)

    @mock.patch("core.ops_status.celery_app.control.inspect")
    def test_celery_ok_when_ping_replies(self, inspect_mock):
        inspect_mock.return_value.ping.return_value = {
            "w@host": {"ok": "pong"},
        }
        result = core.ops_status._check_celery_worker(timeout=0.5)
        self.assertTrue(result.ok)
        self.assertIn("w@host", result.detail)
