__all__ = ["Command"]

from django.core.management.base import BaseCommand

from core.tasks import retry_pending_alerts


class Command(BaseCommand):
    help = "Deliver due Telegram alerts."  # noqa: A003

    def handle(self, *args, **options):
        retry_pending_alerts()
