__all__ = [
    "get_axes_client_ip",
    "get_request_client_ip",
    "peer_is_trusted",
    "staff_may_manage_documents",
    "verified_staff_required",
    "require_verified_staff_patterns",
]

import ipaddress
import socket

from django.conf import settings
from django.contrib.auth.decorators import user_passes_test


def _trusted_proxy_ips():
    configured = getattr(settings, "TRUSTED_PROXY_IPS", None)
    if configured is None:
        return frozenset({"127.0.0.1", "::1"})

    return frozenset(str(ip).strip() for ip in configured if str(ip).strip())


def _trusted_proxy_networks():
    configured = getattr(settings, "TRUSTED_PROXY_CIDRS", None)
    if not configured:
        return ()

    networks = []
    for raw in configured:
        text = str(raw).strip()
        if not text:
            continue

        try:
            networks.append(ipaddress.ip_network(text, strict=False))
        except ValueError:
            continue

    return tuple(networks)


def peer_is_trusted(remote: str) -> bool:
    if remote in _trusted_proxy_ips():
        return True

    try:
        addr = ipaddress.ip_address(remote)
    except ValueError:
        return False

    return any(addr in network for network in _trusted_proxy_networks())


def get_request_client_ip(request):
    """
    Client IP for rate limits and security alerts.

    X-Forwarded-For is honored only when REMOTE_ADDR is a trusted reverse
    proxy (loopback or this project's compose network CIDR). Otherwise
    REMOTE_ADDR is used so clients cannot rotate rate-limit buckets by
    spoofing XFF.
    """
    if request is None:
        return "unknown"

    remote = (request.META.get("REMOTE_ADDR") or "").strip() or "unknown"
    if peer_is_trusted(remote):
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip() or remote

    return remote


def _parse_ip(value: str) -> str | None:
    if "%" in value:
        return None

    try:
        return str(ipaddress.ip_address(value.strip()))
    except ValueError:
        return None


def get_axes_client_ip(request) -> str | None:
    peer = _parse_ip(request.META.get("REMOTE_ADDR", ""))
    forwarded = _parse_ip(request.META.get("HTTP_X_FORWARDED_FOR", ""))
    proxy = settings.AXES_TRUSTED_PROXY_HOST
    if not (peer and forwarded and proxy):
        return peer

    try:
        addresses = socket.getaddrinfo(proxy, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return peer

    # Nginx overwrites X-Forwarded-For with a single address.
    if any(_parse_ip(address[4][0]) == peer for address in addresses):
        return forwarded

    return peer


def staff_may_manage_documents(user):
    return user.is_authenticated and user.is_staff and user.is_verified()


def verified_staff_required(view_func):
    """OTP-verified staff only (same bar as admin document upload)."""
    return user_passes_test(
        staff_may_manage_documents,
        login_url="two_factor:login",
    )(view_func)


def require_verified_staff_patterns(urlpatterns):
    """Wrap URLPattern callbacks so include() stays behind 2FA."""
    for pattern in urlpatterns:
        callback = getattr(pattern, "callback", None)
        if callback is not None:
            pattern.callback = verified_staff_required(callback)

    return urlpatterns
