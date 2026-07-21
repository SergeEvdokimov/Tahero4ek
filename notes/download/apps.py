__all__ = ["DownloadConfig"]

import django.apps


class DownloadConfig(django.apps.AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "download"
    verbose_name = verbose_name_plural = "загрузки"
