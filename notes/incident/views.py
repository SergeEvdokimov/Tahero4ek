__all__ = ["IncidentCreateView", "IncidentStatusView"]

import json
import logging
import secrets

from django.db import transaction
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from core.logging_events import current_request_id
from core.models import TelegramAlert
import core.rate_limit
from incident.models import Incident
from incident.services import (
    create_incident_from_payload,
    public_incident_payload,
    STATUS_RATE_LIMIT,
    STATUS_RATE_WINDOW_SECONDS,
)
from incident.spam import is_auto_quarantined
from incident.tasks import send_new_incident_alert

logger = logging.getLogger(__name__)


def _json_body(request) -> dict:
    if not request.body:
        return {}

    try:
        raw = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}

    return raw if isinstance(raw, dict) else {}


def _honeypot_fake_response():
    """Opaque fake token — status URL 404s; bots learn nothing useful."""
    token = secrets.token_urlsafe(32)
    return JsonResponse(
        {
            "ok": True,
            "token": token,
            "status": Incident.Status.NEW,
            "status_url": f"/hacked/t/{token}",
        },
        status=201,
    )


def _maybe_alert_new_incident(incident) -> None:
    if is_auto_quarantined(incident):
        transaction.on_commit(
            lambda: logger.info(
                "Incident quarantined",
                extra={
                    "event": "incident.quarantined",
                    "incident_id": incident.pk,
                },
            ),
        )
        return

    alert = TelegramAlert.objects.create(
        incident=incident,
        request_id=current_request_id.get(),
    )

    def enqueue_alert():
        logger.info(
            "Incident accepted",
            extra={
                "event": "incident.created",
                "incident_id": incident.pk,
                "alert_id": alert.pk,
                "request_id": alert.request_id,
            },
        )
        send_new_incident_alert.apply_async(args=(incident.pk,), retry=False)

    transaction.on_commit(enqueue_alert, robust=True)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class IncidentCreateView(View):
    """POST /api/incident/ — public disclosure ticket create."""

    http_method_names = ["get", "post", "head", "options"]

    def get(self, request):
        return JsonResponse({"status": "ok", "ready": True})

    @transaction.atomic
    def post(self, request):
        data = _json_body(request)
        incident, errors = create_incident_from_payload(
            request=request,
            data=data,
        )
        if errors:
            status = 429 if "detail" in errors else 400
            return JsonResponse({"ok": False, "errors": errors}, status=status)

        if incident is None:
            return _honeypot_fake_response()

        _maybe_alert_new_incident(incident)

        return JsonResponse(
            {
                "ok": True,
                "token": incident.public_token,
                "status": incident.status,
                "status_url": incident.status_path(),
            },
            status=201,
        )


class IncidentStatusView(View):
    """GET /api/incident/t/<token>/ — public status by secret token."""

    http_method_names = ["get", "head", "options"]

    def get(self, request, token: str):
        if core.rate_limit.rate_limit_exceeded(
            request,
            scope="incident_status",
            limit=STATUS_RATE_LIMIT,
            window_seconds=STATUS_RATE_WINDOW_SECONDS,
        ):
            response = JsonResponse(
                {"detail": "Слишком много запросов."},
                status=429,
            )
            response["Retry-After"] = str(STATUS_RATE_WINDOW_SECONDS)
            response["Referrer-Policy"] = "no-referrer"
            return response

        cleaned = (token or "").strip()
        if not cleaned or len(cleaned) > 64:
            response = JsonResponse({"detail": "Not found."}, status=404)
            response["Referrer-Policy"] = "no-referrer"
            return response

        try:
            incident = Incident.objects.get(public_token=cleaned)
        except Incident.DoesNotExist:
            response = JsonResponse({"detail": "Not found."}, status=404)
            response["Referrer-Policy"] = "no-referrer"
            return response

        response = JsonResponse(public_incident_payload(incident))
        response["Referrer-Policy"] = "no-referrer"
        response["Cache-Control"] = "private, no-store"
        return response
