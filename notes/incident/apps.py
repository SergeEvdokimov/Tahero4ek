__all__ = ["IncidentConfig"]

import django.apps


class IncidentConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "incident"
    verbose_name = "Заявки"
