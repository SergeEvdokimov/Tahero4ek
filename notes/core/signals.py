__all__ = [
    "notify_staff_verified_login",
    "notify_staff_otp_failure",
    "notify_login_brute_force",
    "notify_axes_lockout",
    "reset_login_failure_counter",
]

import hashlib
import html
import logging

import axes.signals
import django.contrib.auth.signals
import django.core.cache
import django.dispatch
import two_factor.signals

import core.auth_utils
import core.telegram_notify

logger = logging.getLogger(__name__)

LOGIN_FAILURE_ALERT_THRESHOLD = 3
LOGIN_FAILURE_CACHE_TTL = 3600
LOGIN_FAILURE_ALERT_COOLDOWN = 900

OTP_FAILURE_ALERT_THRESHOLD = 3
OTP_FAILURE_CACHE_TTL = 3600
OTP_FAILURE_ALERT_COOLDOWN = 900

LOCKOUT_ALERT_COOLDOWN = 300


def _failure_cache_key(client_ip):
    return f"login_failures:{client_ip}"


def _failure_alert_cache_key(client_ip):
    return f"login_fail_alert:{client_ip}"


def _otp_failure_cache_key(client_ip):
    return f"otp_failures:{client_ip}"


def _otp_failure_alert_cache_key(client_ip):
    return f"otp_fail_alert:{client_ip}"


def _lockout_alert_cache_key(username, ip_address):
    raw = f"{username or ''}:{ip_address or ''}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"tg_lockout_alert:{digest}"


def _login_method_label(device):
    if device is None:
        return "2FA"

    class_name = device.__class__.__name__.lower()
    if "static" in class_name:
        return "резервный код"

    return "TOTP"


@django.dispatch.receiver(two_factor.signals.user_verified)
def notify_staff_verified_login(sender, request, user, device, **kwargs):
    if not user.is_staff:
        return

    reset_login_failure_counter(sender, request, user, device=device, **kwargs)
    if request is not None:
        client_ip = core.auth_utils.get_request_client_ip(request)
        django.core.cache.cache.delete(_otp_failure_cache_key(client_ip))
        django.core.cache.cache.delete(_otp_failure_alert_cache_key(client_ip))

    client_ip = core.auth_utils.get_request_client_ip(request)
    user_agent = "unknown"
    if request is not None:
        user_agent = request.META.get("HTTP_USER_AGENT", "unknown")

    staff_label = "superuser" if user.is_superuser else "staff"
    method_label = _login_method_label(device)
    logger.info(
        "Staff 2FA login verified",
        extra={"event": "auth.staff_verified", "client_ip": client_ip},
    )
    message = (
        "<b>Вход в Django admin</b> (2FA подтверждён)\n"
        f"<b>Пользователь:</b> {html.escape(user.username)} ({staff_label})\n"
        f"<b>Способ:</b> {method_label}\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>User-Agent:</b> {html.escape(user_agent[:200])}"
    )
    core.telegram_notify.schedule_telegram_message(message)


def notify_staff_otp_failure(request, user):
    """Alert after repeated invalid staff 2FA codes from one IP."""
    if request is None or not getattr(user, "is_staff", False):
        return

    client_ip = core.auth_utils.get_request_client_ip(request)
    cache_key = _otp_failure_cache_key(client_ip)
    failure_count = django.core.cache.cache.get(cache_key, 0) + 1
    django.core.cache.cache.set(
        cache_key,
        failure_count,
        OTP_FAILURE_CACHE_TTL,
    )

    if failure_count < OTP_FAILURE_ALERT_THRESHOLD:
        return

    alert_key = _otp_failure_alert_cache_key(client_ip)
    if (
        failure_count > OTP_FAILURE_ALERT_THRESHOLD
        and django.core.cache.cache.get(alert_key)
    ):
        return

    user_agent = request.META.get("HTTP_USER_AGENT", "unknown")
    logger.warning(
        "Staff OTP failure threshold",
        extra={
            "event": "auth.otp_threshold",
            "client_ip": client_ip,
            "attempts": failure_count,
        },
    )
    message = (
        "<b>Подозрительная активность: подбор 2FA-кода</b>\n"
        f"<b>Пользователь:</b> <code>{html.escape(user.username)}</code>\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>Неудачных попыток:</b> {failure_count}\n"
        f"<b>User-Agent:</b> {html.escape(user_agent[:200])}"
    )
    core.telegram_notify.schedule_telegram_message(message)
    django.core.cache.cache.set(alert_key, True, OTP_FAILURE_ALERT_COOLDOWN)


@django.dispatch.receiver(django.contrib.auth.signals.user_login_failed)
def notify_login_brute_force(sender, credentials, request, **kwargs):
    if request is None:
        return

    client_ip = core.auth_utils.get_request_client_ip(request)
    username = (credentials or {}).get("username", "unknown")
    cache_key = _failure_cache_key(client_ip)
    failure_count = django.core.cache.cache.get(cache_key, 0) + 1
    django.core.cache.cache.set(
        cache_key,
        failure_count,
        LOGIN_FAILURE_CACHE_TTL,
    )

    if failure_count < LOGIN_FAILURE_ALERT_THRESHOLD:
        return

    alert_key = _failure_alert_cache_key(client_ip)
    if (
        failure_count > LOGIN_FAILURE_ALERT_THRESHOLD
        and django.core.cache.cache.get(
            alert_key,
        )
    ):
        return

    user_agent = request.META.get("HTTP_USER_AGENT", "unknown")
    logger.warning(
        "Login failure threshold",
        extra={
            "event": "auth.login_threshold",
            "client_ip": client_ip,
            "attempts": failure_count,
        },
    )
    message = (
        "<b>Подозрительная активность: подбор пароля</b>\n"
        f"<b>Логин:</b> <code>{html.escape(str(username)[:150])}</code>\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>Неудачных попыток:</b> {failure_count}\n"
        f"<b>User-Agent:</b> {html.escape(user_agent[:200])}"
    )
    core.telegram_notify.schedule_telegram_message(message)
    django.core.cache.cache.set(alert_key, True, LOGIN_FAILURE_ALERT_COOLDOWN)


@django.dispatch.receiver(axes.signals.user_locked_out)
def notify_axes_lockout(
    sender,
    request,
    username=None,
    ip_address=None,
    **kwargs,
):
    alert_key = _lockout_alert_cache_key(username, ip_address)
    if django.core.cache.cache.get(alert_key):
        return

    path = "?"
    user_agent = "unknown"
    if request is not None:
        path = getattr(request, "path", "?")
        user_agent = request.META.get("HTTP_USER_AGENT", "unknown")

    logger.warning(
        "Login locked",
        extra={"event": "auth.lockout", "client_ip": ip_address},
    )
    message = (
        "<b>django-axes: аккаунт заблокирован</b>\n"
        f"<b>Логин:</b> <code>"
        f"{html.escape(str(username or 'unknown'))}</code>\n"
        f"<b>IP:</b> <code>"
        f"{html.escape(str(ip_address or 'unknown'))}</code>\n"
        f"<b>Path:</b> <code>{html.escape(path)}</code>\n"
        f"<b>User-Agent:</b> {html.escape(user_agent[:200])}"
    )
    core.telegram_notify.schedule_telegram_message(message)
    django.core.cache.cache.set(alert_key, True, LOCKOUT_ALERT_COOLDOWN)


def reset_login_failure_counter(sender, request, user, **kwargs):
    if request is None:
        return

    client_ip = core.auth_utils.get_request_client_ip(request)
    django.core.cache.cache.delete(_failure_cache_key(client_ip))
    django.core.cache.cache.delete(_failure_alert_cache_key(client_ip))
