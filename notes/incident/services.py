__all__ = [
    "TITLE_MAX",
    "DESCRIPTION_MAX",
    "LOGIN_MAX",
    "CONTACT_MAX",
    "RATE_LIMIT",
    "RATE_WINDOW_SECONDS",
    "STATUS_RATE_LIMIT",
    "STATUS_RATE_WINDOW_SECONDS",
    "create_incident_from_payload",
    "public_incident_payload",
]

import re

import core.rate_limit
from incident.models import Incident, IncidentLog
from incident.spam import (
    QUARANTINE_NOTE_PREFIX,
    should_quarantine_incident,
)

_CONTACT_URL_RE = re.compile(r"https?://|www\.", re.I)

TITLE_MAX = 200
DESCRIPTION_MAX = 10_000
DESCRIPTION_MIN = 20
LOGIN_MAX = 150
CONTACT_MAX = 200

RATE_LIMIT = 5
RATE_WINDOW_SECONDS = 60 * 60
STATUS_RATE_LIMIT = 60
STATUS_RATE_WINDOW_SECONDS = 60


def _clean_text(value, *, max_len: int) -> str:
    text = (value or "").replace("\r\n", "\n").replace("\r", "\n")
    # Strip tags-ish noise without introducing HTML deps.
    text = text.replace("<", " ").replace(">", " ")
    return text.strip()[:max_len]


def _contact_error(contact: str) -> str | None:
    """Light validation: one contact, not a link dump / essay."""
    if not contact:
        return None

    if len(_CONTACT_URL_RE.findall(contact)) >= 2:
        return "Укажите один контакт, без списка ссылок."

    if contact.count("@") >= 3:
        return "Укажите один ник или email."

    if contact.count(" ") > 8:
        return "Слишком длинный контакт — ник, email или телефон."

    return None


def public_incident_payload(incident: Incident) -> dict:
    return {
        "status": incident.status,
        "status_display": incident.get_status_display(),
        "category": incident.category,
        "category_display": incident.get_category_display(),
        "title": incident.title,
        "author": incident.reporter_login,
        "created_at": incident.created_at.isoformat(),
        "updated_at": incident.updated_at.isoformat(),
        "replies": [
            {
                "message": row.message,
                "created_at": row.created_at.isoformat(),
            }
            for row in incident.logs.filter(
                action=IncidentLog.Action.REPLY,
            ).order_by("created_at")
        ],
        "timeline": _public_timeline(incident),
    }


def _status_label(code: str) -> str:
    try:
        return str(Incident.Status(code).label)
    except ValueError:
        return code


def _public_timeline(incident: Incident) -> list[dict]:
    """Status changes only. Staff notes and field edits stay in admin."""
    points = [
        {
            "status": Incident.Status.NEW,
            "label": str(Incident.Status.NEW.label),
            "created_at": incident.created_at.isoformat(),
        },
    ]
    rows = incident.logs.filter(
        action=IncidentLog.Action.STATUS,
    ).order_by("created_at")
    for row in rows:
        code = row.to_status or ""
        if not code or points[-1]["status"] == code:
            continue

        points.append(
            {
                "status": code,
                "label": _status_label(code),
                "created_at": row.created_at.isoformat(),
            },
        )

    if points[-1]["status"] != incident.status:
        points.append(
            {
                "status": incident.status,
                "label": incident.get_status_display(),
                "created_at": incident.updated_at.isoformat(),
            },
        )

    return points


def create_incident_from_payload(*, request, data: dict):
    """
    Validate + create Incident.

    Returns (incident|None, error_dict|None).
    A filled honeypot returns (None, None).
    """
    if (data.get("website") or data.get("company_url") or "").strip():
        # Honeypot filled — treat as bot; caller returns fake success.
        return None, None

    if core.rate_limit.rate_limit_exceeded(
        request,
        scope="incident_create",
        limit=RATE_LIMIT,
        window_seconds=RATE_WINDOW_SECONDS,
    ):
        return (
            None,
            {"detail": "Слишком много заявок. Попробуйте позже."},
        )

    category = (data.get("category") or Incident.Category.AUTH).strip()
    if category not in Incident.Category.values:
        return None, {"category": "Некорректная категория."}

    title = _clean_text(data.get("title"), max_len=TITLE_MAX)
    if len(title) < 5:
        return None, {"title": "Укажите тему (минимум 5 символов)."}

    description = _clean_text(
        data.get("description"),
        max_len=DESCRIPTION_MAX,
    )
    if len(description) < DESCRIPTION_MIN:
        return (
            None,
            {
                "description": (
                    f"Опишите подробнее (минимум {DESCRIPTION_MIN} символов)."
                ),
            },
        )

    login = _clean_text(
        data.get("login") or data.get("reporter_login") or "",
        max_len=LOGIN_MAX,
    )
    contact = _clean_text(
        data.get("contact")
        or data.get("reporter_contact")
        or data.get("email")
        or data.get("reporter_email")
        or "",
        max_len=CONTACT_MAX,
    )
    contact_err = _contact_error(contact)
    if contact_err:
        return None, {"contact": contact_err}

    ip = core.rate_limit.client_ip(request)

    ua = (request.META.get("HTTP_USER_AGENT") or "")[:512]
    staff_notes = ""
    if should_quarantine_incident(
        title=title,
        description=description,
        login=login,
        contact=contact,
    ):
        staff_notes = (
            f"{QUARANTINE_NOTE_PREFIX} heuristic spam score; "
            "Telegram alert skipped."
        )

    incident = Incident.objects.create(
        category=category,
        title=title,
        description=description,
        reporter_login=login,
        reporter_contact=contact,
        reporter_ip=ip,
        user_agent=ua,
        staff_notes=staff_notes,
    )
    return incident, None
