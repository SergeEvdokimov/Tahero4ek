__all__ = ["ChessConfig"]

import django.apps


class ChessConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "chess"
    verbose_name = verbose_name_plural = "шахматы"

    def ready(self):
        import chess.signals  # noqa: F401
