__all__ = ["HttpFailureWindow", "TelegramAlert", "TelegramDeliveryHealth"]

from django.db import models
from django.utils import timezone


class TelegramAlert(models.Model):
    """Pending deliveries and receipts for new incident notifications."""

    incident = models.OneToOneField(
        "incident.Incident",
        null=True,
        on_delete=models.CASCADE,
    )
    text = models.TextField(blank=True)
    request_id = models.CharField(max_length=32, blank=True, default="")
    is_operator_notice = models.BooleanField(default=False)
    parse_mode = models.CharField(max_length=16, default="HTML")
    next_attempt_at = models.DateTimeField(default=timezone.now, db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    delivered_at = models.DateTimeField(null=True)

    class Meta:
        default_permissions = ()


class TelegramDeliveryHealth(models.Model):
    """Singleton shared by the Celery worker and the independent timer."""

    opened_at = models.DateTimeField(null=True)
    warning_alert_id = models.BigIntegerField(null=True)

    class Meta:
        default_permissions = ()


class HttpFailureWindow(models.Model):
    operation = models.CharField(max_length=250, primary_key=True)
    started_at = models.DateTimeField(default=timezone.now)
    failures = models.PositiveIntegerField(default=0)
    announced = models.BooleanField(default=False)

    class Meta:
        default_permissions = ()
