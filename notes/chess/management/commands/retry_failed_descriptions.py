__all__ = ["Command"]

from django.core.management.base import BaseCommand

import chess.models
import chess.tasks


class Command(BaseCommand):
    help = (  # noqa: A003
        "Re-queue GigaChat descriptions for games that failed "
        "and still have an empty public description."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--slug",
            default="",
            help="Retry one game by slug (default: all failed).",
        )

    def handle(self, *args, **options):
        failed = chess.models.SpecialGame.DescriptionStatus.FAILED
        games = chess.models.SpecialGame.objects.filter(
            description_status=failed,
        )
        slug = (options.get("slug") or "").strip()
        if slug:
            games = games.filter(slug=slug)

        queued = 0
        skipped = 0
        for game in games:
            if chess.tasks.schedule_description_generation(game):
                queued += 1
            else:
                skipped += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"GigaChat retry: queued={queued}, skipped={skipped}",
            ),
        )
