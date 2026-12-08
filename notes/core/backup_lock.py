__all__ = ["MediaBackupWriteMiddleware", "media_write_lock"]

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse


_write_locked = ContextVar("notes_media_write_locked", default=False)
_READ_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


@contextmanager
def media_write_lock(*, blocking=True):
    """Allow writes to share a lock that backups hold exclusively."""
    path = settings.BACKUP_WRITE_LOCK
    if not path or _write_locked.get():
        yield True
        return

    # The VPS and containers share the inode through the logs volume.
    import fcntl

    operation = fcntl.LOCK_SH
    if not blocking:
        operation |= fcntl.LOCK_NB

    with Path(path).open("rb") as lock:
        try:
            fcntl.flock(lock, operation)
        except BlockingIOError:
            yield False
            return

        token = _write_locked.set(True)
        try:
            yield True
        finally:
            _write_locked.reset(token)


class MediaBackupWriteMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method in _READ_METHODS:
            return self.get_response(request)

        with media_write_lock(blocking=False) as allowed:
            if allowed:
                return self.get_response(request)

        return HttpResponse(
            "Backup in progress. Please retry shortly.",
            status=503,
            headers={"Retry-After": "30", "Cache-Control": "no-store"},
        )
