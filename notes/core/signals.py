__all__ = [
    "notify_staff_verified_login",
    "notify_login_brute_force",
    "reset_login_failure_counter",
]

import django.contrib.auth.signals
import django.core.cache
import django.dispatch

import core.auth_utils
import core.telegram_notify
import two_factor.signals

LOGIN_FAILURE_ALERT_THRESHOLD = 3
LOGIN_FAILURE_CACHE_TTL = 3600
LOGIN_FAILURE_ALERT_COOLDOWN = 900


def _failure_cache_key(client_ip):
    return f"login_failures:{client_ip}"


def _failure_alert_cache_key(client_ip):
    return f"login_fail_alert:{client_ip}"


@django.dispatch.receiver(two_factor.signals.user_verified)
def notify_staff_verified_login(sender, request, user, device, **kwargs):
    if not user.is_staff:
        return

    reset_login_failure_counter(sender, request, user, device=device, **kwargs)

    client_ip = core.auth_utils.get_request_client_ip(request)
    user_agent = "unknown"
    if request is not None:
        user_agent = request.META.get("HTTP_USER_AGENT", "unknown")

    staff_label = "superuser" if user.is_superuser else "staff"
    message = (
        "<b>Вход в Django admin</b> (2FA подтверждён)\n"
        f"<b>Пользователь:</b> {user.username} ({staff_label})\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>User-Agent:</b> {user_agent[:200]}"
    )
    core.telegram_notify.send_telegram_message(message)


@django.dispatch.receiver(django.contrib.auth.signals.user_login_failed)
def notify_login_brute_force(sender, credentials, request, **kwargs):
    if request is None:
        return

    client_ip = core.auth_utils.get_request_client_ip(request)
    username = (credentials or {}).get("username", "unknown")
    cache_key = _failure_cache_key(client_ip)
    failure_count = django.core.cache.cache.get(cache_key, 0) + 1
    django.core.cache.cache.set(cache_key, failure_count, LOGIN_FAILURE_CACHE_TTL)

    if failure_count < LOGIN_FAILURE_ALERT_THRESHOLD:
        return

    alert_key = _failure_alert_cache_key(client_ip)
    if failure_count > LOGIN_FAILURE_ALERT_THRESHOLD and django.core.cache.cache.get(
        alert_key,
    ):
        return

    user_agent = request.META.get("HTTP_USER_AGENT", "unknown")
    message = (
        "<b>Подозрительная активность: подбор пароля</b>\n"
        f"<b>Логин:</b> <code>{username}</code>\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>Неудачных попыток:</b> {failure_count}\n"
        f"<b>User-Agent:</b> {user_agent[:200]}"
    )
    core.telegram_notify.send_telegram_message(message)
    django.core.cache.cache.set(alert_key, True, LOGIN_FAILURE_ALERT_COOLDOWN)


def reset_login_failure_counter(sender, request, user, **kwargs):
    if request is None:
        return

    client_ip = core.auth_utils.get_request_client_ip(request)
    django.core.cache.cache.delete(_failure_cache_key(client_ip))
    django.core.cache.cache.delete(_failure_alert_cache_key(client_ip))
