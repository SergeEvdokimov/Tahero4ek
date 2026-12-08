__all__ = ["ChessConfig"]

import django.apps


class ChessConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "chess"
    verbose_name = verbose_name_plural = "шахматы"

    def ready(self):
        # ChessRiskAnalysis lives in a separate module so models.py
        # stays manageable. Import during setup for Django registration.
        import chess.risk_models  # noqa: F401
        import chess.signals  # noqa: F401
