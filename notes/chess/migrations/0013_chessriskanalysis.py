# Generated for personalized chess mistake-risk integration.

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("chess", "0012_specialgame_description_help_text"),
    ]

    operations = [
        migrations.CreateModel(
            name="ChessRiskAnalysis",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "В очереди"),
                            ("running", "Анализируется"),
                            ("done", "Готово"),
                            ("failed", "Ошибка"),
                        ],
                        db_index=True,
                        default="pending",
                        max_length=16,
                        verbose_name="Статус",
                    ),
                ),
                (
                    "model_version",
                    models.CharField(
                        default="v3",
                        max_length=32,
                        verbose_name="Версия модели",
                    ),
                ),
                (
                    "threshold_cp",
                    models.PositiveSmallIntegerField(
                        default=200,
                        verbose_name="Порог серьёзной ошибки (cp)",
                    ),
                ),
                (
                    "payload",
                    models.JSONField(
                        blank=True,
                        default=dict,
                        verbose_name="Результат анализа",
                    ),
                ),
                (
                    "error",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=250,
                        verbose_name="Ошибка",
                    ),
                ),
                (
                    "started_at",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="Начало анализа",
                    ),
                ),
                (
                    "finished_at",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="Окончание анализа",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True, verbose_name="Создано"
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(
                        auto_now=True, verbose_name="Обновлено"
                    ),
                ),
                (
                    "game",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="risk_analysis",
                        to="chess.specialgame",
                        verbose_name="Партия",
                    ),
                ),
            ],
            options={
                "verbose_name": "ML-анализ риска партии",
                "verbose_name_plural": "ML-анализы риска партий",
                "ordering": ["-updated_at"],
            },
        ),
    ]
