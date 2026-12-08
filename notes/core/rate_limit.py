__all__ = ["client_ip", "increment_counter", "rate_limit_exceeded"]

from contextlib import contextmanager
import hashlib
import math
import threading
import time

from django.core.cache import caches
from django.core.cache.backends.db import DatabaseCache
from django.db import connections, router, transaction

import core.auth_utils

_local_lock = threading.Lock()


def client_ip(request):
    return core.auth_utils.get_request_client_ip(request)


@contextmanager
def _counter_lock(backend, key):
    if isinstance(backend, DatabaseCache):
        alias = router.db_for_write(backend.cache_model_class)
        connection = connections[alias]
        if connection.vendor == "postgresql":
            lock_id = int.from_bytes(
                hashlib.blake2b(
                    backend.make_key(key).encode(),
                    digest_size=8,
                    person=b"notes-rate-limit",
                ).digest(),
                "big",
                signed=True,
            )
            with transaction.atomic(using=alias):
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT pg_advisory_xact_lock(%s)",
                        [lock_id],
                    )

                yield

            return

    with _local_lock:
        yield


def increment_counter(key, *, window_seconds):
    backend = caches["default"]
    with _counter_lock(backend, key):
        now = time.time()
        saved = backend.get(key)
        count, expires = (
            saved
            if isinstance(saved, tuple)
            else (saved or 0, now + window_seconds)
        )
        if expires <= now:
            count, expires = 0, now + window_seconds

        count += 1
        # DatabaseCache rounds timestamps to seconds. The stored deadline
        # controls the window even if the backend keeps the entry longer.
        backend.set(key, (count, expires), math.ceil(expires - now) + 1)
        return count


def rate_limit_exceeded(request, *, scope, limit, window_seconds):
    """
    Fixed-window counter in Django cache.

    Returns True when the caller should be rejected (429).
    """
    ip = client_ip(request)
    digest = hashlib.sha256(f"{scope}:{ip}".encode("utf-8")).hexdigest()[:32]
    cache_key = f"rl:{scope}:{digest}"
    count = increment_counter(cache_key, window_seconds=window_seconds)
    return count > limit
