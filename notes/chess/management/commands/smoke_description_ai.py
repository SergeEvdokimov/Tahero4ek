__all__ = ["Command"]

from pathlib import Path
from types import SimpleNamespace

from django.core.management.base import BaseCommand, CommandError

import chess.description_ai

SAMPLE_PGN = """[Event "Rated Blitz game"]
[Site "https://lichess.org"]
[White "serge"]
[Black "TestOpponent"]
[Result "1-0"]
[WhiteElo "1850"]
[BlackElo "1820"]
[Opening "Sicilian Defense"]
[ECO "B20"]

1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6 6. Be3 e5 7. Nb3
Be6 8. f3 Be7 9. Qd2 O-O 10. O-O-O Nbd7 11. g4 b5 12. g5 Nh5 13. Rg1
Nb6 14. Kb1 Nc4 15. Bxc4 bxc4 16. Nc5 Qc7 17. Nxe6 fxe6 18. Qd5 Kh8
19. Qxe6 Bxg5 20. Bxg5 Qb7 21. Nd5 Rae8 22. Qd6 Rf7 23. Ne7 Rf6
24. Qxf6 1-0
"""


class Command(BaseCommand):
    help = (  # noqa: A003
        "Live smoke: send PGN (+ optional seed) to the configured "
        "description AI provider."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--seed",
            default="",
            help="Optional user notes to prepend to the PGN.",
        )
        parser.add_argument(
            "--pgn-file",
            default="",
            help="Path to a PGN file (default: built-in sample).",
        )

    def handle(self, *args, **options):
        from django.conf import settings

        if not settings.DEBUG:
            raise CommandError(
                "smoke_description_ai разрешён только при DEBUG=True.",
            )

        pgn_file = (options.get("pgn_file") or "").strip()
        if pgn_file:
            try:
                with Path(pgn_file).open(encoding="utf-8") as handle:
                    pgn = handle.read()
            except OSError as exc:
                raise CommandError(f"Cannot read PGN: {exc}") from exc
        else:
            pgn = SAMPLE_PGN

        seed = options.get("seed") or ""
        game = SimpleNamespace(pgn=pgn)
        prompt = chess.description_ai.build_description_prompt(
            game,
            seed=seed,
        )
        self.stdout.write("Prompt (user message):")
        self.stdout.write(prompt)
        self.stdout.write("")
        try:
            text = chess.description_ai.generate_description_text(
                game,
                seed=seed,
            )
        except chess.description_ai.DescriptionAIError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS("OK:"))
        self.stdout.write(text)
