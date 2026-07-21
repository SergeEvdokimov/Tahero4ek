import django.forms

import chess.models
import core.forms

__all__ = [
    "SpecialGameForm",
    "GameScreenshotForm",
    "ChessRatingForm",
    "ChessPuzzleForm",
    "RatingHistoryForm",
]


class SpecialGameForm(core.forms.BootstrapForm):
    """Форма для особой партии"""

    class Meta:
        model = chess.models.SpecialGame
        fields = [
            chess.models.SpecialGame.title.field.name,
            chess.models.SpecialGame.slug.field.name,
            chess.models.SpecialGame.date_played.field.name,
            chess.models.SpecialGame.opponent.field.name,
            chess.models.SpecialGame.opponent_rating.field.name,
            chess.models.SpecialGame.my_rating.field.name,
            chess.models.SpecialGame.result.field.name,
            chess.models.SpecialGame.platform.field.name,
            chess.models.SpecialGame.time_control.field.name,
            chess.models.SpecialGame.pgn.field.name,
            chess.models.SpecialGame.description.field.name,
            chess.models.SpecialGame.opening.field.name,
            chess.models.SpecialGame.moves.field.name,
            chess.models.SpecialGame.my_accuracy.field.name,
            chess.models.SpecialGame.opponent_accuracy.field.name,
            chess.models.SpecialGame.main_image.field.name,
            chess.models.SpecialGame.is_featured.field.name,
            chess.models.SpecialGame.show_on_home.field.name,
            chess.models.SpecialGame.order.field.name,
            chess.models.SpecialGame.game_url.field.name,
        ]
        widgets = {
            "date_played": django.forms.DateInput(attrs={"type": "date"}),
            "pgn": django.forms.Textarea(
                attrs={
                    "rows": 10,
                    "style": "font-family: monospace;",
                    "placeholder": '[Event "Live Chess"]\n[Site "Chess.com"]\n'
                    '[Date "2024.01.15"]\n...',
                },
            ),
            "description": django.forms.Textarea(attrs={"rows": 4}),
        }


class GameScreenshotForm(core.forms.BootstrapForm):
    """Форма для скриншотов партии"""

    class Meta:
        model = chess.models.GameScreenshot
        fields = ["image", "caption", "order"]
        widgets = {
            "caption": django.forms.TextInput(
                attrs={"placeholder": "Описание скриншота..."},
            ),
        }


class ChessRatingForm(core.forms.BootstrapForm):
    """Форма для обновления рейтингов"""

    class Meta:
        model = chess.models.ChessRating
        fields = [
            chess.models.ChessRating.rating.field.name,
            chess.models.ChessRating.peak_rating.field.name,
            chess.models.ChessRating.games_played.field.name,
            chess.models.ChessRating.win_rate.field.name,
            chess.models.ChessRating.is_active.field.name,
        ]
        widgets = {
            "rating": django.forms.NumberInput(attrs={"min": 0, "max": 3500}),
            "peak_rating": django.forms.NumberInput(
                attrs={"min": 0, "max": 3500},
            ),
            "games_played": django.forms.NumberInput(attrs={"min": 0}),
            "win_rate": django.forms.NumberInput(
                attrs={"min": 0, "max": 100, "step": 0.1},
            ),
        }


class ChessPuzzleForm(core.forms.BootstrapForm):
    """Форма для рейтингов в пазлах"""

    class Meta:
        model = chess.models.ChessPuzzle
        fields = [
            chess.models.ChessPuzzle.platform.field.name,
            chess.models.ChessPuzzle.puzzle_rating.field.name,
            chess.models.ChessPuzzle.peak_puzzle_rating.field.name,
            chess.models.ChessPuzzle.puzzles_solved.field.name,
            chess.models.ChessPuzzle.success_rate.field.name,
        ]
        widgets = {
            "puzzle_rating": django.forms.NumberInput(
                attrs={"min": 0, "max": 3500},
            ),
            "peak_puzzle_rating": django.forms.NumberInput(
                attrs={"min": 0, "max": 3500},
            ),
            "puzzles_solved": django.forms.NumberInput(attrs={"min": 0}),
            "success_rate": django.forms.NumberInput(
                attrs={"min": 0, "max": 100, "step": 0.1},
            ),
        }


class RatingHistoryForm(core.forms.BootstrapForm):
    """Форма для истории рейтингов"""

    class Meta:
        model = chess.models.RatingHistory
        fields = [
            chess.models.RatingHistory.platform.field.name,
            chess.models.RatingHistory.rating_type.field.name,
            chess.models.RatingHistory.rating.field.name,
            chess.models.RatingHistory.date.field.name,
            chess.models.RatingHistory.games_played.field.name,
            chess.models.RatingHistory.win_rate.field.name,
            chess.models.RatingHistory.event.field.name,
            chess.models.RatingHistory.event_type.field.name,
            chess.models.RatingHistory.notes.field.name,
        ]
        widgets = {
            "date": django.forms.DateInput(attrs={"type": "date"}),
            "notes": django.forms.Textarea(attrs={"rows": 3}),
        }
