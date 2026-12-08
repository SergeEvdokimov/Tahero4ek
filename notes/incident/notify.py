__all__ = [
    "alert_owner_new_incident",
]

import html

from django.conf import settings

import core.telegram_notify


def _site_origin() -> str:
    return (getattr(settings, "PUBLIC_SITE_ORIGIN", "") or "").rstrip("/")


def _admin_url(incident) -> str:
    return f"{_site_origin()}/admin/incident/incident/{incident.pk}/change/"


def alert_owner_new_incident(incident) -> bool:
    """Send only the ticket number, category and admin link to Telegram."""
    admin_url = html.escape(_admin_url(incident), quote=True)
    text = (
        "<b>Новое сообщение об уязвимости</b>\n"
        f"#{incident.pk} [{html.escape(incident.get_category_display())}]\n"
        f'<a href="{admin_url}">Открыть заявку</a>'
    )
    return core.telegram_notify.send_telegram_message(text)
