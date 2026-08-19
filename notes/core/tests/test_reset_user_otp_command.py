__all__ = ["ResetUserOtpCommandTests"]

from io import StringIO

import django.contrib.auth.models
from django.core.management import call_command
from django.core.management.base import CommandError
import django.test
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice


class ResetUserOtpCommandTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = django.contrib.auth.models.User.objects.create_user(
            username="otp_reset_user",
            password="pass12345",
        )

    def test_missing_user_raises(self):
        with self.assertRaises(CommandError) as ctx:

            call_command("reset_user_otp", "no-such-user", "--yes")

        self.assertIn("not found", str(ctx.exception).lower())

    def test_requires_yes_flag(self):
        with self.assertRaises(CommandError) as ctx:

            call_command("reset_user_otp", "otp_reset_user")

        self.assertIn("--yes", str(ctx.exception))

    def test_yes_deletes_totp_and_static_devices(self):
        TOTPDevice.objects.create(
            user=self.user,
            name="default",
            confirmed=True,
        )
        StaticDevice.objects.create(
            user=self.user,
            name="backup",
            confirmed=True,
        )
        self.assertEqual(TOTPDevice.objects.filter(user=self.user).count(), 1)
        self.assertEqual(
            StaticDevice.objects.filter(user=self.user).count(),
            1,
        )

        stdout = StringIO()
        call_command(
            "reset_user_otp",
            "otp_reset_user",
            "--yes",
            stdout=stdout,
        )

        self.assertEqual(TOTPDevice.objects.filter(user=self.user).count(), 0)
        self.assertEqual(
            StaticDevice.objects.filter(user=self.user).count(),
            0,
        )
        output = stdout.getvalue()
        self.assertIn("otp_reset_user", output)
        self.assertIn("totp=1", output)
        self.assertIn("static=1", output)
