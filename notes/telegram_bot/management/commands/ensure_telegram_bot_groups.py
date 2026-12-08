__all__ = ["Command"]

from django.core.management.base import BaseCommand, CommandError

from telegram_bot.auth import (
    enforce_production_owner_id,
    ensure_owner_bootstrap_link,
    OwnerIdMisconfigured,
)
from telegram_bot.permissions import ensure_bot_groups


class Command(BaseCommand):
    help = (  # noqa: A003
        "Create Bot Owner/Operator groups and optional "
        "TELEGRAM_OWNER_ID link. In production (DEBUG=False) aborts if "
        "TELEGRAM_OWNER_ID ≠ TELEGRAM_EXPECTED_OWNER_ID."
    )

    def handle(self, *args, **options):
        try:
            enforce_production_owner_id()
        except OwnerIdMisconfigured as exc:
            raise CommandError(str(exc)) from exc

        ensure_bot_groups()
        self.stdout.write(self.style.SUCCESS("Bot groups ensured."))
        link = ensure_owner_bootstrap_link()
        if link is None:
            self.stdout.write(
                "Owner bootstrap: skipped "
                "(no TELEGRAM_OWNER_ID, already linked, or refused).",
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Owner link: telegram_id={link.telegram_id} "
                    f"user={link.user_id}",
                ),
            )
