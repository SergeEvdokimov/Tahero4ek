import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0006_reporter_login_nickname_help"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="IncidentLog",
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
                    "action",
                    models.CharField(
                        choices=[
                            ("status", "Смена статуса"),
                            ("reply", "Ответ репортеру"),
                            ("note", "Заметка staff"),
                            ("fields", "Правка полей"),
                            ("quarantine", "Карантин"),
                        ],
                        max_length=32,
                        verbose_name="действие",
                    ),
                ),
                (
                    "from_status",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=32,
                        verbose_name="старый статус",
                    ),
                ),
                (
                    "to_status",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=32,
                        verbose_name="новый статус",
                    ),
                ),
                (
                    "message",
                    models.TextField(
                        blank=True,
                        default="",
                        verbose_name="текст",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        db_index=True,
                        verbose_name="когда",
                    ),
                ),
                (
                    "actor",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="incident_logs",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="кто",
                    ),
                ),
                (
                    "incident",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="logs",
                        to="incident.incident",
                        verbose_name="заявка",
                    ),
                ),
            ],
            options={
                "verbose_name": "Лог заявки",
                "verbose_name_plural": "Логи заявок",
                "ordering": ("-created_at",),
                "permissions": (),
                "default_permissions": (),
            },
        ),
    ]
