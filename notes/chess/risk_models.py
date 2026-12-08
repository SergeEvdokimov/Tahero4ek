__all__ = ["ChessRiskAnalysis"]

import django.db.models


class ChessRiskAnalysis(django.db.models.Model):
    """Persisted post-game personalized mistake-risk analysis."""

    class Status(django.db.models.TextChoices):
        PENDING = "pending", "В очереди"
        RUNNING = "running", "Анализируется"
        DONE = "done", "Готово"
        FAILED = "failed", "Ошибка"

    game = django.db.models.OneToOneField(
        "chess.SpecialGame",
        on_delete=django.db.models.CASCADE,
        related_name="risk_analysis",
        verbose_name="Партия",
    )
    status = django.db.models.CharField(
        "Статус",
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    model_version = django.db.models.CharField(
        "Версия модели",
        max_length=32,
        default="v3",
    )
    threshold_cp = django.db.models.PositiveSmallIntegerField(
        "Порог серьёзной ошибки (cp)",
        default=200,
    )
    payload = django.db.models.JSONField(
        "Результат анализа",
        default=dict,
        blank=True,
    )
    error = django.db.models.CharField(
        "Ошибка",
        max_length=250,
        blank=True,
        default="",
    )
    started_at = django.db.models.DateTimeField(
        "Начало анализа",
        null=True,
        blank=True,
    )
    finished_at = django.db.models.DateTimeField(
        "Окончание анализа",
        null=True,
        blank=True,
    )
    created_at = django.db.models.DateTimeField(
        "Создано",
        auto_now_add=True,
    )
    updated_at = django.db.models.DateTimeField(
        "Обновлено",
        auto_now=True,
    )

    class Meta:
        verbose_name = "ML-анализ риска партии"
        verbose_name_plural = "ML-анализы риска партий"
        ordering = ["-updated_at"]

    def __str__(self):
        return (
            f"{self.game} — {self.get_status_display()} ({self.model_version})"
        )
