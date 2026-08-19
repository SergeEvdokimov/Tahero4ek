__all__ = [
    "invalidate_chess_games_on_special_game_write",
    "invalidate_chess_payloads_on_rating_write",
]

import django.db.models.signals
import django.dispatch

import chess.cache
import chess.models


@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=chess.models.ChessRating,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=chess.models.ChessRating,
)
@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=chess.models.RatingHistory,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=chess.models.RatingHistory,
)
def invalidate_chess_payloads_on_rating_write(**kwargs):
    chess.cache.invalidate_chess_payload_cache()


@django.dispatch.receiver(
    django.db.models.signals.post_save,
    sender=chess.models.SpecialGame,
)
@django.dispatch.receiver(
    django.db.models.signals.post_delete,
    sender=chess.models.SpecialGame,
)
def invalidate_chess_games_on_special_game_write(**kwargs):
    chess.cache.invalidate_chess_games_cache()
