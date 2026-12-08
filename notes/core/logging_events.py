__all__ = [
    "EventFormatter",
    "RequestIdMiddleware",
    "current_request_id",
    "logging_config",
]

from contextvars import ContextVar
from datetime import datetime, timezone
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import uuid


current_request_id = ContextVar("notes_request_id", default="")
_REQUEST_ID = re.compile(r"[0-9a-f]{32}")
_EVENT = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+")
_APP_NAMES = ("api", "chess", "core", "download", "experience", "incident")


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from core.auth_utils import peer_is_trusted
        from core.http_alerts import observe_response

        value = request.META.get("HTTP_X_REQUEST_ID", "")
        peer = request.META.get("REMOTE_ADDR", "")
        if not (_REQUEST_ID.fullmatch(value) and peer_is_trusted(peer)):
            value = uuid.uuid4().hex

        request.request_id = value
        token = current_request_id.set(value)
        try:
            response = self.get_response(request)
            observe_response(request, response.status_code)
            response["X-Request-ID"] = value
            return response
        finally:
            current_request_id.reset(token)


class EventFormatter(logging.Formatter):
    """Only emit typed fields. Framework messages and exception text may
    contain request secrets, even on routes added after this formatter.
    """

    def __init__(self, release):
        super().__init__()
        self.release = release

    def format(self, record):  # noqa: A003
        code = getattr(record, "event", "")
        if not isinstance(code, str) or not _EVENT.fullmatch(code):
            code = (
                "http.error"
                if record.name == "django.request"
                else "runtime.diagnostic"
            )

        data = {
            "time": datetime.fromtimestamp(
                record.created,
                timezone.utc,
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": code,
            "logger": record.name,
            "release": self.release,
        }
        request_id = (
            getattr(record, "request_id", "")
            or getattr(
                getattr(record, "request", None),
                "request_id",
                "",
            )
            or current_request_id.get()
        )
        if isinstance(request_id, str) and _REQUEST_ID.fullmatch(request_id):
            data["request_id"] = request_id

        for field in ("status_code", "incident_id", "alert_id", "attempts"):
            value = getattr(record, field, None)
            if type(value) is int:
                data[field] = value

        if code.startswith("auth."):
            try:
                ip = ipaddress.ip_address(record.client_ip)
                if not getattr(ip, "scope_id", None):
                    data["ip"] = str(ip)

            except (AttributeError, ValueError):
                pass

        if code == "runtime.diagnostic":
            location = f"{record.module}.{record.funcName}"
            data["source"] = f"{location}:{record.lineno}"

        if record.exc_info and record.exc_info[0]:
            data["exception"] = record.exc_info[0].__name__
            tb = record.exc_info[2]
            if tb is not None:
                while tb.tb_next:
                    tb = tb.tb_next

                frame = tb.tb_frame.f_code
                filename = Path(frame.co_filename).name
                data["source"] = f"{filename}:{tb.tb_lineno}:{frame.co_name}"

        return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def logging_config(base_dir):
    manifest = base_dir.parent / "frontend" / "package.json"
    if not manifest.is_file():
        manifest = base_dir / "release-package.json"

    version = os.environ.get("NOTES_RELEASE")
    if not version and manifest.is_file():
        version = json.loads(manifest.read_text(encoding="utf-8"))["version"]

    levels = dict.fromkeys(_APP_NAMES, "WARNING")
    levels.update(
        {
            "core.signals": "INFO",
            "core.tasks": "INFO",
            "incident": "INFO",
            "django": "WARNING",
            "django.request": "ERROR",
            "django.server": "ERROR",
            "axes": "ERROR",
            "celery": "WARNING",
            "celery.task": "WARNING",
        },
    )
    module = os.environ.get("NOTES_DEBUG_LOGGER", "")
    if module and module.split(".")[0] in _APP_NAMES:
        levels[module] = "DEBUG"

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "event": {"()": EventFormatter, "release": version or "unknown"},
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "event",
            },
        },
        "loggers": {
            name: {"handlers": [], "level": level, "propagate": True}
            for name, level in levels.items()
        },
        "root": {"level": "WARNING", "handlers": ["console"]},
    }
