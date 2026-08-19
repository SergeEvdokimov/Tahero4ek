__all__ = []

from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from chess.models import ChessPuzzle, ChessRating, RatingHistory, SpecialGame
from experience.models import Experience, ExperienceDocument, Skill


class Command(BaseCommand):
    help = (  # noqa: A003
        "Clear portfolio content tables and loaddata "
        "fixtures/prod_content.json (or --path). "
        "Does not touch auth/OTP/sessions."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default="",
            help=(
                "Fixture JSON path "
                "(default: notes/fixtures/prod_content.json)."
            ),
        )
        parser.add_argument(
            "--keep-existing",
            action="store_true",
            help="Do not delete existing content rows before load.",
        )

    def handle(self, *args, **options):
        fixture = options["path"].strip()
        if fixture:
            path = Path(fixture)
        else:
            path = (
                Path(__file__).resolve().parents[3]
                / "fixtures"
                / "prod_content.json"
            )

        if not path.is_file():
            raise CommandError(f"Fixture not found: {path}")

        if not options["keep_existing"]:
            ExperienceDocument.objects.all().delete()
            Experience.objects.all().delete()
            Skill.objects.all().delete()
            RatingHistory.objects.all().delete()
            SpecialGame.objects.all().delete()
            ChessPuzzle.objects.all().delete()
            ChessRating.objects.all().delete()
            self.stdout.write("cleared content tables")

        call_command("loaddata", str(path), verbosity=1)
        self.stdout.write(self.style.SUCCESS(f"loaded {path}"))
