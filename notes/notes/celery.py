__all__ = ["app"]

import os

from celery import Celery
from celery.signals import setup_logging

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "notes.settings")

app = Celery("notes")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@setup_logging.connect
def use_django_logging(**kwargs):
    # Django has installed LOGGING by this point. Receiving this signal
    # prevents Celery from installing a second, free-text task handler.
    return None
