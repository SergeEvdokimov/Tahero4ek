__all__ = ["Command"]

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from incident.models import Incident


class Command(BaseCommand):
    """
    Retention helper for disclosure tickets.

    Default: delete CLOSED incidents older than --days (90).
    Does not touch open statuses unless --any-status.
    """

    help = "Purge old incident tickets (retention)."  # noqa: A003

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=90,
            help="Delete rows with created_at older than this many days.",
        )
        parser.add_argument(
            "--any-status",
            action="store_true",
            help=(
                "Include non-closed statuses "
                "(dangerous; default closed only)."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print count only; do not delete.",
        )

    def handle(self, *args, **options):
        days = max(1, int(options["days"]))
        cutoff = timezone.now() - timedelta(days=days)
        qs = Incident.objects.filter(created_at__lt=cutoff)
        if not options["any_status"]:
            qs = qs.filter(status=Incident.Status.CLOSED)

        count = qs.count()
        if options["dry_run"]:
            self.stdout.write(
                self.style.WARNING(
                    f"dry-run: would delete {count} incident(s) "
                    f"older than {days} day(s).",
                ),
            )
            return

        deleted, _ = qs.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {deleted} incident row(s) older than {days} day(s).",
            ),
        )
