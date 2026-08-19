__all__ = ["client_ip", "rate_limit_exceeded"]

import hashlib

from django.core.cache import cache

import core.auth_utils


def client_ip(request):
    return core.auth_utils.get_request_client_ip(request)


def rate_limit_exceeded(request, *, scope, limit, window_seconds):
    """
    Fixed-window counter in Django cache.

    Returns True when the caller should be rejected (429).
    """
    ip = client_ip(request)
    digest = hashlib.sha256(f"{scope}:{ip}".encode("utf-8")).hexdigest()[:32]
    cache_key = f"rl:{scope}:{digest}"
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.add(cache_key, 1, timeout=window_seconds)
        count = 1

    return count > limit
