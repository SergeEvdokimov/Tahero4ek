__all__ = [
    "ChessRatingManager",
    "ChessPuzzleManager",
    "SpecialGameManager",
]

import django.db.models

import chess.models


class ChessRatingManager(django.db.models.Manager):
    def get_ratings(self):
        return (
            self.get_queryset()
            .filter(
                is_active=True,
            )
            .only(
                chess.models.ChessRating.platform.field.name,
                chess.models.ChessRating.time_control.field.name,
                chess.models.ChessRating.rating.field.name,
                chess.models.ChessRating.peak_rating.field.name,
                chess.models.ChessRating.games_played.field.name,
                chess.models.ChessRating.win_rate.field.name,
                chess.models.ChessRating.last_updated.field.name,
                chess.models.ChessRating.is_active.field.name,
            )
            .order_by(
                chess.models.ChessRating.platform.field.name,
                chess.models.ChessRating.time_control.field.name,
            )
        )


class ChessPuzzleManager(django.db.models.Manager):
    def get_puzzles(self):
        return (
            self.get_queryset()
            .only(
                chess.models.ChessPuzzle.platform.field.name,
                chess.models.ChessPuzzle.puzzle_rating.field.name,
                chess.models.ChessPuzzle.peak_puzzle_rating.field.name,
                chess.models.ChessPuzzle.puzzles_solved.field.name,
                chess.models.ChessPuzzle.success_rate.field.name,
                chess.models.ChessPuzzle.last_updated.field.name,
            )
            .order_by(chess.models.ChessPuzzle.platform.field.name)
        )


class SpecialGameManager(django.db.models.Manager):
    def get_featured_games(self):
        return (
            self.get_queryset()
            .filter(
                show_on_home=True,
                ready_to_publish=True,
            )
            .only(
                chess.models.SpecialGame.title.field.name,
                chess.models.SpecialGame.description.field.name,
                chess.models.SpecialGame.opponent.field.name,
                chess.models.SpecialGame.opening.field.name,
                chess.models.SpecialGame.platform.field.name,
                chess.models.SpecialGame.time_control.field.name,
                chess.models.SpecialGame.result.field.name,
                chess.models.SpecialGame.my_accuracy.field.name,
                chess.models.SpecialGame.opponent_accuracy.field.name,
                chess.models.SpecialGame.game_url.field.name,
                chess.models.SpecialGame.date_played.field.name,
                chess.models.SpecialGame.slug.field.name,
                chess.models.SpecialGame.board_thumb.field.name,
                chess.models.SpecialGame.main_image.field.name,
                chess.models.SpecialGame.my_rating.field.name,
                chess.models.SpecialGame.opponent_rating.field.name,
                chess.models.SpecialGame.moves.field.name,
            )
            .order_by(f"-{chess.models.SpecialGame.date_played.field.name}")[
                :3
            ]
        )
