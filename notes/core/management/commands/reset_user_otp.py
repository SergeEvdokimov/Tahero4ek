__all__ = ["Command"]

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice


class Command(BaseCommand):
    help = (  # noqa: A003
        "Delete TOTP/static OTP devices for a user so the next admin login "
        "opens 2FA setup (QR)."
    )

    def add_arguments(self, parser):
        parser.add_argument("username", type=str)
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Confirm deletion without an interactive prompt.",
        )

    def handle(self, *args, **options):
        username = options["username"]
        user_model = get_user_model()
        try:
            user = user_model.objects.get(username=username)
        except user_model.DoesNotExist as exc:
            raise CommandError(f"User {username!r} not found") from exc

        if not options["yes"]:
            raise CommandError("Refusing to delete OTP devices without --yes")

        totp_deleted, _ = TOTPDevice.objects.filter(user=user).delete()
        static_deleted, _ = StaticDevice.objects.filter(user=user).delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"Removed OTP devices for {username}: "
                f"totp={totp_deleted}, static={static_deleted}. "
                "Next /admin login will open 2FA setup.",
            ),
        )
