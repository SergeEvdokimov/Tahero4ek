__all__ = ["Command"]

from django.core.management.base import BaseCommand

import chess.lichess_thumbs


class Command(BaseCommand):
    help = (  # noqa: A003
        "Download Lichess board thumbnails into local media "
        "(SpecialGame.board_thumb)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-download even when board_thumb already exists.",
        )

    def handle(self, *args, **options):
        result = chess.lichess_thumbs.sync_lichess_board_thumbs(
            force=options["force"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Lichess thumbs: "
                f"ok={result['ok']}, "
                f"failed={result['failed']}, "
                f"skipped={result['skipped']}",
            ),
        )
