__all__ = ["Command"]

from django.core.management.base import BaseCommand, CommandError

import chess.models
import chess.risk_models
import chess.risk_service
import chess.risk_tasks


class Command(BaseCommand):
    help = (  # noqa: A003
        "Queue personalized post-game ML risk analysis for existing "
        "Lichess games."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--slug",
            default="",
            help="Queue one published game by slug",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help=(
                "Max supported Rapid/Blitz games to queue (not a raw "
                "slice of all published games; default: 20)"
            ),
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Requeue games even when a completed analysis already exists",
        )

    def handle(self, *args, **options):
        slug = (options.get("slug") or "").strip()
        limit = max(1, min(int(options.get("limit") or 20), 500))
        force = bool(options.get("force"))

        games = chess.models.SpecialGame.objects.filter(
            ready_to_publish=True,
        ).order_by("-date_played", "-pk")
        if slug:
            games = games.filter(slug=slug)
            if not games.exists():
                raise CommandError(f"Published game not found: {slug}")

        else:
            # Candidate pool: published Lichess Rapid/Blitz. --limit counts
            # successful queues only; unsupported-after-PGN-sync and already
            # done games are skipped without consuming the quota.
            games = games.filter(
                platform=chess.models.ChessRating.Platform.LICHESS,
                time_control__in=[
                    chess.models.ChessRating.TimeControl.BLITZ,
                    chess.models.ChessRating.TimeControl.RAPID,
                ],
            )
            if not force:
                games = games.exclude(
                    risk_analysis__status=(
                        chess.risk_models.ChessRiskAnalysis.Status.DONE
                    ),
                )

        queued = 0
        skipped = 0
        for game in games.iterator():
            if not slug and queued >= limit:
                break

            if not chess.risk_service.is_supported_game(game):
                skipped += 1
                continue

            try:
                analysis = game.risk_analysis
            except chess.risk_models.ChessRiskAnalysis.DoesNotExist:
                analysis = None

            if (
                analysis is not None
                and analysis.status
                == chess.risk_models.ChessRiskAnalysis.Status.DONE
                and not force
            ):
                skipped += 1
                continue

            if chess.risk_tasks.schedule_risk_analysis(game):
                queued += 1
                self.stdout.write(f"queued {game.slug} ({game.lichess_id})")
            else:
                skipped += 1

        self.stdout.write(
            self.style.SUCCESS(f"queued={queued} skipped={skipped}"),
        )
