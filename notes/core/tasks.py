__all__ = ["deliver_telegram_alert", "retry_pending_alerts"]

from datetime import timedelta
import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from core.models import TelegramAlert, TelegramDeliveryHealth
from core.telegram_notify import send_telegram_message
from incident.notify import alert_owner_new_incident
from incident.spam import is_auto_quarantined

logger = logging.getLogger(__name__)
OUTAGE_ATTEMPTS = 3


def _update_delivery_health(recovered):
    # Called inside the delivery transaction. Only sustained failures and
    # their recovery take this lock; ordinary deliveries never touch it.
    states = TelegramDeliveryHealth.objects.select_for_update()
    state, _ = states.get_or_create(pk=1)
    if recovered:
        if (
            not state.opened_at
            or TelegramAlert.objects.filter(
                delivered_at=None,
                attempts__gte=OUTAGE_ATTEMPTS,
                is_operator_notice=False,
            ).exists()
        ):
            return

        # If Telegram itself was down, send one dated recovery summary
        # instead of delivering a stale outage notification afterwards.
        TelegramAlert.objects.filter(pk=state.warning_alert_id).delete()
        since = state.opened_at.strftime("%Y-%m-%d %H:%M UTC")
        text = f"Notes: доставка Telegram восстановилась. Сбой с {since}."
        TelegramAlert.objects.create(text=text, is_operator_notice=True)
        state.opened_at = None
        state.warning_alert_id = None
        event = "telegram.delivery_restored"
        level = logging.INFO
    elif not state.opened_at:
        warning = TelegramAlert.objects.create(
            text="Notes: уведомление не доставлено после трёх попыток. "
            "Очередь продолжает доставку.",
            is_operator_notice=True,
        )
        state.opened_at = timezone.now()
        state.warning_alert_id = warning.pk
        event = "telegram.delivery_impaired"
        level = logging.ERROR
    else:
        return

    state.save(update_fields=["opened_at", "warning_alert_id"])
    transaction.on_commit(
        lambda: logger.log(level, event, extra={"event": event}),
    )


@shared_task(ignore_result=True)
@transaction.atomic
def deliver_telegram_alert(alert_id):
    alert = (
        TelegramAlert.objects.select_for_update(skip_locked=True)
        .filter(
            pk=alert_id,
            delivered_at=None,
            next_attempt_at__lte=timezone.now(),
        )
        .first()
    )
    if alert is None:
        return

    if alert.incident_id:
        if is_auto_quarantined(alert.incident):
            alert.delete()
            if alert.attempts >= OUTAGE_ATTEMPTS:
                _update_delivery_health(recovered=True)

            return

        sent = alert_owner_new_incident(alert.incident)
    else:
        sent = send_telegram_message(alert.text, parse_mode=alert.parse_mode)

    fields = {
        "request_id": alert.request_id,
        "alert_id": alert.pk,
        "incident_id": alert.incident_id,
        "attempts": alert.attempts + 1,
    }
    if sent:
        if alert.incident_id:
            alert.delivered_at = timezone.now()
            alert.save(update_fields=["delivered_at"])
        else:
            alert.delete()

        if alert.incident_id or alert.attempts:
            transaction.on_commit(
                lambda: logger.info(
                    "Telegram delivered",
                    extra={**fields, "event": "telegram.delivered"},
                ),
            )

        if not alert.is_operator_notice and alert.attempts >= OUTAGE_ATTEMPTS:
            _update_delivery_health(recovered=True)

        return

    alert.attempts += 1
    minutes = min(60, 2 ** min(alert.attempts - 1, 6))
    alert.next_attempt_at = timezone.now() + timedelta(minutes=minutes)
    alert.save(update_fields=["attempts", "next_attempt_at"])
    if alert.attempts == 1:
        transaction.on_commit(
            lambda: logger.warning(
                "Telegram delivery deferred",
                extra={**fields, "event": "telegram.delivery_deferred"},
            ),
        )

    if alert.attempts == OUTAGE_ATTEMPTS and not alert.is_operator_notice:
        _update_delivery_health(recovered=False)


def retry_pending_alerts():
    ids = list(
        TelegramAlert.objects.filter(
            delivered_at=None,
            next_attempt_at__lte=timezone.now(),
        )
        .order_by("next_attempt_at")
        .values_list("pk", flat=True)[:25],
    )
    for alert_id in ids:
        deliver_telegram_alert(alert_id)
