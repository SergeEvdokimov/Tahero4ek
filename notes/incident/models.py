__all__ = ["Incident", "IncidentLog", "record_incident_log"]

import secrets

from django.conf import settings
from django.db import models


def generate_incident_token() -> str:
    return secrets.token_urlsafe(32)


class Incident(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        ACKNOWLEDGED = "acknowledged", "Принята"
        REJECTED = "rejected", "Отклонена"
        CLOSED = "closed", "Закрыта"

    class Category(models.TextChoices):
        AUTH = "auth", "Auth / доступ"
        IDOR = "idor", "IDOR / чужие объекты"
        INJECTION = "injection", "XSS / инъекции"
        CSRF = "csrf", "CSRF / сессии"
        RATE_LIMIT = "rate_limit", "Rate limit / брутфорс"
        INFO_LEAK = "info_leak", "Утечка данных / логов"
        INFRA = "infra", "Инфра / мисконфиг"
        BUG = "bug", "Функциональный баг"
        ABUSE = "abuse", "Abuse / спам"
        OTHER = "other", "Другое"

    public_token = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        default=generate_incident_token,
        editable=False,
        verbose_name="Токен",
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
        verbose_name="Статус",
    )
    category = models.CharField(
        max_length=32,
        choices=Category.choices,
        default=Category.AUTH,
        verbose_name="Категория",
    )
    title = models.CharField(max_length=200, verbose_name="Тема")
    description = models.TextField(verbose_name="Описание")
    reporter_login = models.CharField(
        max_length=150,
        blank=True,
        default="",
        help_text="Ник / псевдоним репортера, опционально.",
        verbose_name="Ник",
    )
    reporter_contact = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text="Свободный контакт: Telegram, email и т.п.",
        verbose_name="Контакт",
    )
    reporter_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="IP",
    )
    user_agent = models.CharField(
        max_length=512,
        blank=True,
        default="",
        verbose_name="Браузер",
    )
    staff_notes = models.TextField(
        blank=True,
        default="",
        verbose_name="Заметки",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="Создана",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Обновлена",
    )

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        ordering = ("-created_at",)
        # No auth.Permission rows — access is superuser-only via admin gates.
        default_permissions = ()
        permissions = ()

    def __str__(self):
        return f"#{self.pk} {self.title[:60]}"

    def status_path(self) -> str:
        return f"/hacked/t/{self.public_token}"


class IncidentLog(models.Model):
    """Append-only audit row for an admin action on an incident."""

    class Action(models.TextChoices):
        STATUS = "status", "Смена статуса"
        REPLY = "reply", "Ответ репортеру"
        NOTE = "note", "Заметка staff"
        FIELDS = "fields", "Правка полей"
        QUARANTINE = "quarantine", "Карантин"

    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        related_name="logs",
        verbose_name="Заявка",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="incident_logs",
        verbose_name="Кто",
    )
    action = models.CharField(
        max_length=32,
        choices=Action.choices,
        verbose_name="Действие",
    )
    from_status = models.CharField(
        max_length=32,
        blank=True,
        default="",
        verbose_name="Старый статус",
    )
    to_status = models.CharField(
        max_length=32,
        blank=True,
        default="",
        verbose_name="Новый статус",
    )
    message = models.TextField(
        blank=True,
        default="",
        verbose_name="Текст",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="Когда",
    )

    class Meta:
        verbose_name = "Лог заявки"
        verbose_name_plural = "Логи заявок"
        ordering = ("-created_at",)
        default_permissions = ()
        permissions = ()

    def __str__(self):
        stamp = self.created_at.strftime("%Y-%m-%d %H:%M")
        return f"#{self.incident_id} {self.action} @ {stamp}"


def record_incident_log(
    incident,
    *,
    actor,
    action,
    from_status="",
    to_status="",
    message="",
):
    return IncidentLog.objects.create(
        incident=incident,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        from_status=from_status or "",
        to_status=to_status or "",
        message=message or "",
    )
