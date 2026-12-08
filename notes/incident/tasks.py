__all__ = ["send_new_incident_alert"]

from celery import shared_task

from core.models import TelegramAlert
from core.tasks import deliver_telegram_alert
from incident.models import Incident


@shared_task(ignore_result=True)
def send_new_incident_alert(incident_id: int) -> None:
    # Jobs already published by the preceding release carry an incident ID.
    if Incident.objects.filter(pk=incident_id).exists():
        alert, _ = TelegramAlert.objects.get_or_create(incident_id=incident_id)
        deliver_telegram_alert(alert.pk)
